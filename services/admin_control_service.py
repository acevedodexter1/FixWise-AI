"""State-changing controls for administrators.

Every function here is reached only from an admin-only POST route. The browser never
supplies a filesystem path, a SQL fragment or a model name: file keys are looked up in
a catalog built from the files that actually exist on disk, and every change is written
to the audit log in the same transaction as the change itself.
"""
import json
import os
import tempfile
from datetime import datetime
from pathlib import Path

from flask import current_app
from sqlalchemy import func

from extensions import db
from models import (
    AdminAudit, AdminSetting, AIAnalysis, AILesson, SessionDevice,
    TroubleshootingAnswer, TroubleshootingSession, TroubleshootingStep, User,
)
from services import (
    ai_service, decision_tree_service as tree, knowledge_service,
    retrieval_service, source_service, tutorial_service,
)

MAX_FILE_CHARS = 200_000


class ControlError(ValueError):
    """A control was refused; the message is safe to show to the administrator."""


# ---------- audit ----------

def _audit(actor_id, action, target_type="", target_id=None, detail=""):
    db.session.add(AdminAudit(
        actor_id=actor_id,
        action=action,
        target_type=target_type,
        target_id=str(target_id) if target_id is not None else None,
        detail=str(detail)[:500],
    ))


def audit_page(page):
    return AdminAudit.query.order_by(AdminAudit.created_at.desc(), AdminAudit.id.desc()).paginate(
        page=page, per_page=25, error_out=False
    )


# ---------- users ----------

def set_user_role(user_id, role, actor_id):
    """Promote or demote an account, never the caller and never the last admin."""
    if role not in ("USER", "ADMIN"):
        raise ControlError("Choose either User or Admin.")
    user = db.session.get(User, user_id)
    if user is None:
        raise ControlError("That account no longer exists.")
    if user.id == actor_id:
        raise ControlError("You cannot change your own role. Use another admin account.")
    if user.role == role:
        return False
    if user.role == "ADMIN" and role == "USER":
        admins = db.session.query(func.count(User.id)).filter(User.role == "ADMIN").scalar() or 0
        if admins <= 1:
            raise ControlError("At least one admin must remain. Promote another account first.")
    old = user.role
    user.role = role
    _audit(actor_id, "role_change", "user", user.id, f"{old} -> {role}: {user.email}")
    db.session.commit()
    return True


# ---------- sessions ----------

def close_session(session_id, actor_id):
    """Mark a stuck session as unfinished without rewriting the user's transcript."""
    row = db.session.get(TroubleshootingSession, session_id)
    if row is None:
        raise ControlError("That session no longer exists.")
    if row.status != "ACTIVE":
        raise ControlError("That session has already reached a result.")
    row.status = "UNRESOLVED"
    row.final_result = "Closed by an administrator"
    row.completed_at = datetime.now()
    _audit(actor_id, "session_close", "session", row.id, row.problem_description[:120])
    db.session.commit()
    return True


def delete_session(session_id, actor_id):
    """Delete a session and its child rows explicitly, so no orphaned answers remain."""
    row = db.session.get(TroubleshootingSession, session_id)
    if row is None:
        raise ControlError("That session no longer exists.")
    for model in (AIAnalysis, AILesson, TroubleshootingAnswer, TroubleshootingStep, SessionDevice):
        db.session.query(model).filter(model.session_id == row.id).delete(synchronize_session=False)
    db.session.delete(row)
    _audit(actor_id, "session_delete", "session", row.id, row.problem_description[:120])
    db.session.commit()
    return True


# ---------- knowledge files ----------

def _catalog():
    """Only files discovered on disk, keyed by safe ids. Never accept a raw path."""
    catalog = {
        "sources": (source_service.SOURCE_FILE, "sources", "Cited sources", "Reviewed links shown under guided steps."),
        "tutorials": (tutorial_service.TUTORIAL_FILE, "tutorials", "Hands-on guides", "YouTube links used by harder steps."),
        "rag_documents": (retrieval_service.CORPUS_FILE, "rag_documents", "AI evidence notes", "Curated notes given to the AI as evidence."),
        "brand_documents": (retrieval_service.BRAND_CORPUS_FILE, "rag_documents", "Brand evidence notes", "Brand-specific curated notes for the AI."),
    }
    for path in sorted(tree.TREE_DIR.glob("*.json")):
        catalog["tree:" + path.name] = (
            path, "tree", "Decision tree: " + path.stem,
            "Questions, safe steps and referrals. High-risk steps are refused.",
        )
    for path in sorted(knowledge_service.CASES_DIR.glob("*.json")):
        catalog["error:" + path.name] = (
            path, "error_cases", "Error cases: " + path.stem,
            "Known error messages recognised without the AI.",
        )
    return catalog


def editable_files():
    catalog = _catalog()
    return [
        {"key": key, "path": path.name, "group": group, "label": label, "description": description}
        for key, (path, group, label, description) in sorted(
            catalog.items(), key=lambda item: (item[1][1], item[1][0].name)
        )
    ]


def file_details(key):
    entry = _catalog().get(key)
    if entry is None:
        return None
    path, group, label, description = entry
    try:
        content = path.read_text(encoding="utf-8")
    except OSError:
        return None
    return {
        "key": key, "path": path.name, "group": group, "label": label,
        "description": description, "content": content,
    }


def _read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _validate_tree_edit(path, data):
    """Validate the whole tree set with this one file replaced, without mutating globals."""
    if not isinstance(data, dict):
        raise tree.TreeError("a decision tree file must contain a JSON object")
    files, shared = [], {}
    target = Path(path).resolve()
    for candidate in sorted(Path(tree.TREE_DIR).glob("*.json")):
        contents = data if candidate.resolve() == target else _read_json(candidate)
        if candidate.name == tree.SHARED_FILE:
            shared = contents.get("nodes", {})
        else:
            files.append(contents)
    tree.build_knowledge_base(files, shared)
    # A changed category must still fit the curated error cases.
    knowledge_service.build_error_cases(
        [(candidate.name, _read_json(candidate)) for candidate in sorted(Path(knowledge_service.CASES_DIR).glob("*.json"))]
    )


def _validate_error_edit(path, data):
    cases = []
    target = Path(path).resolve()
    for candidate in sorted(Path(knowledge_service.CASES_DIR).glob("*.json")):
        cases.append((candidate.name, data if candidate.resolve() == target else _read_json(candidate)))
    knowledge_service.build_error_cases(cases)


def _validate(key, group, data, path):
    try:
        if group == "sources":
            source_service.validate(data)
        elif group == "tutorials":
            tutorial_service.validate(data)
        elif group == "rag_documents":
            retrieval_service.validate(data, path)
        elif group == "tree":
            _validate_tree_edit(path, data)
        elif group == "error_cases":
            _validate_error_edit(path, data)
        else:
            raise ControlError("This file type cannot be edited here.")
    except ControlError:
        raise
    except ValueError as error:
        raise ControlError(str(error)) from error


def _atomic_write(path, text):
    """Write beside the original and replace it, so a crash cannot leave half a file."""
    path = Path(path)
    descriptor, temporary = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    except Exception:
        if os.path.exists(temporary):
            os.unlink(temporary)
        raise


def _reload_all():
    # Dependencies first: tutorials and sources are referenced by trees, and trees
    # are cited by the evidence index.
    tutorial_service.reload()
    source_service.reload()
    tree.reload()
    knowledge_service.reload()
    retrieval_service.reload()


def save_file(key, text, actor_id):
    """Validate, write atomically and reload. A failed reload puts the old file back."""
    entry = _catalog().get(key)
    if entry is None:
        raise ControlError("That file is not in the editable catalog.")
    path, group, label, _ = entry
    if not isinstance(text, str) or not text.strip():
        raise ControlError("The file is empty.")
    if len(text) > MAX_FILE_CHARS:
        raise ControlError("That file is too large to save from the browser.")
    try:
        data = json.loads(text)
    except ValueError as error:
        raise ControlError(f"Invalid JSON: {error}") from error
    _validate(key, group, data, path)

    old = path.read_text(encoding="utf-8")
    new = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    if new == old:
        return label
    _atomic_write(path, new)
    try:
        _reload_all()
    except Exception:
        current_app.logger.exception("Knowledge edit reload failed; restoring the previous file")
        _atomic_write(path, old)
        try:
            _reload_all()
        except Exception:
            current_app.logger.exception("Could not restore the previous knowledge base")
        raise ControlError("The edit was saved but could not be loaded. The previous file was restored.")
    _audit(actor_id, "knowledge_edit", "file", key, label)
    db.session.commit()
    return label


# ---------- AI controls ----------

def _setting(key, value):
    row = AdminSetting.query.filter_by(key=key).first()
    if row is None:
        db.session.add(AdminSetting(key=key, value=value))
    else:
        row.value = value
    return row


def set_ai_enabled(enabled, actor_id):
    value = "1" if enabled else "0"
    _setting("ai_enabled", value)
    if enabled:
        # Re-enabling is an explicit retry; do not keep an old cooldown.
        ai_service.reset_ai_availability()
    _audit(actor_id, "ai_enable" if enabled else "ai_pause", "setting", "ai_enabled", value)
    db.session.commit()
    return value


def retry_ai(actor_id):
    ai_service.reset_ai_availability()
    _audit(actor_id, "ai_retry", "setting", "ai_cooldown", "cleared")
    db.session.commit()
