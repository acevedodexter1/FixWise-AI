"""Saving troubleshooting sessions to the database (registered users only)."""
import json
from datetime import datetime

from flask import current_app

from extensions import db
from models import (
    AIAnalysis, AILesson, SessionAttachment, SessionDevice, TroubleshootingAnswer,
    TroubleshootingSession, TroubleshootingStep,
)
from services import brand_service
from services import decision_tree_service as tree
from services import conversation_title_service
from services import safety_service
from services import retrieval_service
from services import device_service
from services.i18n_service import detect_language


def create_session(user_id, problem, category, node):
    try:
        row = TroubleshootingSession(
            user_id=user_id,
            problem_description=problem,
            title=conversation_title_service.generate_title(problem, category),
            category=category,
            current_node=node,
        )
        db.session.add(row)
        db.session.commit()
        return row.id
    except Exception:
        db.session.rollback()
        current_app.logger.exception("Could not save the troubleshooting session")
        return None


def stage_session_delete(row):
    """Stage removal of a session and all dependent records in the current transaction."""
    for model in (
        AIAnalysis, AILesson, SessionAttachment, TroubleshootingAnswer,
        TroubleshootingStep, SessionDevice,
    ):
        db.session.query(model).filter(model.session_id == row.id).delete(synchronize_session=False)
    db.session.delete(row)


def owned_by(db_id, user):
    if not user.is_authenticated:
        return False
    row = db.session.get(TroubleshootingSession, db_id)
    return row is not None and row.user_id == user.id


def record_progress(db_id, position, node, entry, next_node, category):
    """Save one answered question or step, then move the session to its next node."""
    try:
        row = db.session.get(TroubleshootingSession, db_id)
        if row is None:
            return False

        # A button or Enter key can submit the same step more than once. Treat an
        # identical record as already saved instead of creating duplicate timeline
        # entries or showing a false persistence error.
        if node["type"] == "question":
            duplicate = (
                TroubleshootingAnswer.query.filter_by(
                    session_id=row.id,
                    position=position,
                    question=entry["text"],
                    answer=entry["answer"],
                ).first()
            )
        else:
            duplicate = (
                TroubleshootingStep.query.filter_by(
                    session_id=row.id,
                    step_number=position,
                    instruction=node["title"],
                    result=entry["answer"],
                ).first()
            )
        if duplicate is not None:
            return True

        if row.status != "ACTIVE":
            return False
        if node["type"] == "question":
            db.session.add(TroubleshootingAnswer(
                session_id=row.id, position=position,
                question=entry["text"], answer=entry["answer"],
            ))
        else:
            db.session.add(TroubleshootingStep(
                session_id=row.id, step_number=position,
                instruction=node["title"], reason=node["why"],
                result=entry["answer"], completed=True,
            ))
        row.category = category
        row.current_node = next_node
        nxt = tree.get_node(next_node)
        if nxt["type"] == "resolved":
            row.status, row.final_result, row.completed_at = "RESOLVED", nxt["cause"], datetime.now()
        elif nxt["type"] == "escalate":
            row.status, row.final_result, row.completed_at = "ESCALATED", nxt["reason"], datetime.now()
        db.session.commit()
        return True
    except Exception:
        db.session.rollback()
        current_app.logger.exception("Could not save troubleshooting progress")
        return False


def mark_abandoned(db_id):
    """The user started over before finishing."""
    try:
        row = db.session.get(TroubleshootingSession, db_id)
        if row is not None and row.status == "ACTIVE":
            row.status, row.completed_at = "UNRESOLVED", datetime.now()
            db.session.commit()
    except Exception:
        db.session.rollback()


def to_ts(row):
    """Rebuild the browser-session state so an unfinished session can continue."""
    device_info = device_service.snapshot_for(row.id)
    brand = brand_service.normalize((device_info or {}).get("brand"))
    return {
        "problem": row.problem_description,
        "category": row.category,
        "node": row.current_node,
        "history": [{"text": i["text"], "answer": i["answer"]} for i in row.timeline()],
        "db_id": row.id,
        # A deterministic key keeps the one-review-per-session rule working after resume
        # without adding a column or a migration.
        "feedback_key": f"saved-{row.id}",
        "experience_level": "beginner",
        "language": detect_language(row.problem_description or ""),
        "revision": 1,
        "analysis": load_analysis(row.id),
        "device_info": device_info,
        "brand_key": brand,
        "device_scope": brand_service.scope_label(brand),
    }


def load_analysis(db_id):
    """The saved understanding of the problem, shaped like the one kept in the browser session."""
    row = (
        AIAnalysis.query.filter_by(session_id=db_id)
        .order_by(AIAnalysis.created_at.desc(), AIAnalysis.id.desc())
        .first()
    )
    if row is None:
        return None
    try:
        symptoms = json.loads(row.symptoms or "[]")
        causes = json.loads(row.possible_causes or "[]")
    except ValueError:
        symptoms, causes = [], []
    evidence_ids = []
    raw = row.ai_response or ""
    start = raw.find("{")
    if start >= 0:
        try:
            saved_payload, _ = json.JSONDecoder().raw_decode(raw[start:])
            evidence_ids = saved_payload.get("evidence_ids", []) if isinstance(saved_payload, dict) else []
        except (TypeError, ValueError):
            evidence_ids = []
    return {
        "summary": safety_service.clean_summary(row.summary or ""),
        "symptoms": symptoms,
        "possible_causes": causes,
        "warning": safety_service.WARNING,
        "source": row.source,
        "evidence_sources": retrieval_service.cited_sources(
            evidence_ids, brand=brand_service.normalize((device_service.snapshot_for(db_id) or {}).get("brand"))
        ),
    }


def save_analysis(db_id, analysis):
    try:
        db.session.add(AIAnalysis(
            session_id=db_id,
            category=analysis["category"],
            summary=analysis["summary"],
            symptoms=json.dumps(analysis["symptoms"]),
            possible_causes=json.dumps(analysis["possible_causes"]),
            source=analysis["source"],
            ai_response=analysis.get("raw", ""),
        ))
        db.session.commit()
    except Exception:
        db.session.rollback()
        current_app.logger.exception("Could not save the AI analysis")


def mark_escalated(db_id, node_id):
    """The request was referred to a professional before any step was tried."""
    try:
        row = db.session.get(TroubleshootingSession, db_id)
        if row is not None and row.status == "ACTIVE":
            row.status, row.final_result, row.completed_at = (
                "ESCALATED", tree.get_node(node_id)["reason"], datetime.now(),
            )
            row.current_node = node_id
            db.session.commit()
    except Exception:
        db.session.rollback()
        current_app.logger.exception("Could not mark the session as escalated")
