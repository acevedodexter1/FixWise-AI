"""Saving troubleshooting sessions to the database (registered users only)."""
import json
from datetime import datetime

from flask import current_app

from extensions import db
from models import AIAnalysis, TroubleshootingAnswer, TroubleshootingSession, TroubleshootingStep
from services import decision_tree_service as tree
from services import safety_service
from services import retrieval_service
from services import device_service


def create_session(user_id, problem, category, node):
    try:
        row = TroubleshootingSession(
            user_id=user_id, problem_description=problem, category=category, current_node=node
        )
        db.session.add(row)
        db.session.commit()
        return row.id
    except Exception:
        db.session.rollback()
        current_app.logger.exception("Could not save the troubleshooting session")
        return None


def save_guest_session(user_id, ts):
    """Persist a completed guest interview and its transcript to the signed-in user's history."""
    try:
        category = ts["category"]
        history = ts["history"]
        final_node_id = ts["node"]
        final_node = tree.get_node(final_node_id)
        if final_node["type"] not in ("resolved", "escalate"):
            raise ValueError("Only completed troubleshooting sessions can be saved here")

        if not history and category == "unknown":
            node_id = final_node_id
        elif history and history[0]["text"] == tree.TREE["pick"]["text"]:
            node_id = "pick"
        else:
            node_id = tree.START_NODES[category]

        transcript = []
        for position, entry in enumerate(history, start=1):
            node = tree.get_node(node_id)
            if entry["text"] != (node["text"] if node["type"] == "question" else node["title"]):
                raise ValueError("The guest interview history does not match the decision tree")

            if node["type"] == "question":
                option = next((item for item in node["options"] if item["label"] == entry["answer"]), None)
                if option is None:
                    raise ValueError("The guest interview contains an unrecognized answer")
                next_node = option["next"]
                transcript.append(("answer", position, entry, node))
            elif node["type"] == "step":
                if entry["answer"] == node.get("fixed_label", "It worked"):
                    next_node = node["fixed"]
                elif entry["answer"] in (node.get("not_fixed_label", "Still not working"), "Already tried (skipped)"):
                    next_node = node["not_fixed"]
                else:
                    raise ValueError("The guest interview contains an unrecognized step result")
                transcript.append(("step", position, entry, node))
            else:
                raise ValueError("The guest interview continued after a terminal result")
            node_id = next_node

        if node_id != final_node_id:
            raise ValueError("The guest interview does not reach its saved result")

        saved_category = tree.category_of(final_node_id) or category
        row = TroubleshootingSession(
            user_id=user_id,
            problem_description=ts["problem"],
            category=saved_category,
            current_node=final_node_id,
        )
        if final_node["type"] == "resolved":
            row.status = "RESOLVED"
            row.final_result = final_node["cause"]
            row.completed_at = datetime.now()
        else:
            row.status = "ESCALATED"
            row.final_result = final_node["reason"]
            row.completed_at = datetime.now()
        db.session.add(row)
        db.session.flush()

        for kind, position, entry, node in transcript:
            if kind == "answer":
                db.session.add(TroubleshootingAnswer(
                    session_id=row.id,
                    position=position,
                    question=entry["text"],
                    answer=entry["answer"],
                ))
            else:
                db.session.add(TroubleshootingStep(
                    session_id=row.id,
                    step_number=position,
                    instruction=node["title"],
                    reason=node["why"],
                    result=entry["answer"],
                    completed=True,
                ))

        analysis = ts.get("analysis") or {}
        if analysis:
            db.session.add(AIAnalysis(
                session_id=row.id,
                category=saved_category,
                summary=analysis.get("summary") or "",
                symptoms=json.dumps(analysis.get("symptoms") or []),
                possible_causes=json.dumps(analysis.get("possible_causes") or []),
                source=analysis.get("source") or "keywords",
                ai_response=analysis.get("raw") or "",
            ))
        db.session.commit()
        if ts.get("device_info"):
            device_service.attach_snapshot(row.id, ts["device_info"])
        return row.id
    except ValueError as error:
        db.session.rollback()
        current_app.logger.warning("Could not save completed guest session: %s", error)
        return None
    except Exception:
        db.session.rollback()
        current_app.logger.exception("Could not save completed guest session")
        return None


def owned_by(db_id, user):
    if not user.is_authenticated:
        return False
    row = db.session.get(TroubleshootingSession, db_id)
    return row is not None and row.user_id == user.id


def record_progress(db_id, position, node, entry, next_node, category):
    """Save one answered question or step, then move the session to its next node."""
    try:
        row = db.session.get(TroubleshootingSession, db_id)
        if row is None or row.status != "ACTIVE":
            return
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
    except Exception:
        db.session.rollback()
        current_app.logger.exception("Could not save troubleshooting progress")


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
    return {
        "problem": row.problem_description,
        "category": row.category,
        "node": row.current_node,
        "history": [{"text": i["text"], "answer": i["answer"]} for i in row.timeline()],
        "db_id": row.id,
        "analysis": load_analysis(row.id),
        "device_info": device_service.snapshot_for(row.id),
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
        "summary": row.summary or "",
        "symptoms": symptoms,
        "possible_causes": causes,
        "warning": safety_service.WARNING,
        "source": row.source,
        "evidence_sources": retrieval_service.cited_sources(evidence_ids),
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
            db.session.commit()
    except Exception:
        db.session.rollback()
        current_app.logger.exception("Could not mark the session as escalated")
