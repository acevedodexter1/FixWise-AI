from flask import Blueprint, abort, current_app, jsonify, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required
from sqlalchemy import or_
from sqlalchemy.exc import SQLAlchemyError

from extensions import db
from models import TroubleshootingSession
from services import attachment_service
from services import decision_tree_service as tree
from services import device_service
from services import time_service
from services import troubleshooting_service as store
from services.conversation_title_service import MAX_TITLE_LENGTH, display_title

history_bp = Blueprint("history", __name__, url_prefix="/dashboard")

STATUS_LABELS = {
    "ACTIVE": "In progress",
    "RESOLVED": "Resolved",
    "ESCALATED": "Professional help recommended",
    "UNRESOLVED": "Not finished",
}


def sidebar_item(row, active_session_id=None):
    return {
        "id": row.id,
        "url": url_for("history.conversation", session_id=row.id),
        "title": display_title(row.title, row.problem_description, row.category),
        "status": row.status,
        "date": time_service.format_datetime(row.created_at, "%b %d") if row.created_at else "",
        "createdAt": time_service.isoformat_local(row.created_at) if row.created_at else "",
        "pinned": row.pinned,
        "active": row.id == active_session_id,
    }


def _own_or_404(session_id):
    row = db.session.get(TroubleshootingSession, session_id)
    if row is None or row.user_id != current_user.id:
        abort(404)
    return row


@history_bp.route("")
@login_required
def index():
    return redirect(url_for("history.list_sessions"))


@history_bp.route("/history")
@login_required
def list_sessions():
    rows = (
        TroubleshootingSession.query.filter_by(user_id=current_user.id)
        .order_by(TroubleshootingSession.created_at.desc())
        .all()
    )
    return render_template(
        "dashboard/history.html",
        rows=rows,
        status_labels=STATUS_LABELS,
        category_labels=tree.CATEGORY_LABELS,
    )


@history_bp.get("/sessions/search")
@login_required
def search_sessions():
    query = " ".join(request.args.get("q", "").split())[:100]
    if not query:
        return jsonify(chats=[])

    pattern = "%" + query.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
    categories = [
        key for key, label in tree.CATEGORY_LABELS.items()
        if query.casefold() in f"{label} help".casefold()
    ]
    filters = [
        TroubleshootingSession.title.ilike(pattern, escape="\\"),
        TroubleshootingSession.problem_description.ilike(pattern, escape="\\"),
        TroubleshootingSession.category.ilike(pattern, escape="\\"),
    ]
    if categories:
        filters.append(TroubleshootingSession.category.in_(categories))

    rows = (
        TroubleshootingSession.query.filter_by(user_id=current_user.id)
        .filter(or_(*filters))
        .order_by(TroubleshootingSession.pinned.desc(), TroubleshootingSession.created_at.desc())
        .all()
    )
    return jsonify(chats=[sidebar_item(row) for row in rows])


@history_bp.route("/session/<int:session_id>")
@login_required
def detail(session_id):
    row = _own_or_404(session_id)
    try:
        node = tree.get_node(row.current_node)
    except KeyError:
        abort(404, description="This saved session uses steps that are no longer available.")
    return render_template(
        "dashboard/session.html",
        row=row,
        node=node,
        timeline=row.timeline(),
        status_labels=STATUS_LABELS,
        category_label=tree.CATEGORY_LABELS.get(row.category, row.category),
        attachments=attachment_service.serialized_for_session(row.id),
        device=device_service.summary(device_service.snapshot_for(row.id)),
    )


@history_bp.route("/session/<int:session_id>/conversation")
@login_required
def conversation(session_id):
    """Open a saved session as a readable chat, like selecting a chat in a chat app."""
    row = _own_or_404(session_id)
    try:
        node = tree.get_node(row.current_node)
    except KeyError:
        abort(404, description="This saved session uses steps that are no longer available.")

    outcome = ""
    if row.status == "RESOLVED":
        outcome = node.get("learn") or node.get("cause") or "This problem looks fixed."
    elif row.status == "ESCALATED":
        outcome = node.get("reason") or "Professional help is recommended for this problem."
    elif row.status in ("ACTIVE", "UNRESOLVED"):
        outcome = node.get("text") or node.get("title") or ""

    return render_template(
        "dashboard/conversation.html",
        row=row,
        title=display_title(row.title, row.problem_description, row.category),
        node=node,
        timeline=row.timeline(),
        outcome=outcome,
        status_labels=STATUS_LABELS,
        category_label=tree.CATEGORY_LABELS.get(row.category, row.category),
        attachments=attachment_service.serialized_for_session(row.id),
        device=device_service.summary(device_service.snapshot_for(row.id)),
    )


@history_bp.route("/session/<int:session_id>", methods=["PATCH", "DELETE"])
@login_required
def manage_session(session_id):
    row = _own_or_404(session_id)
    if request.method == "PATCH":
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return jsonify(error="Invalid conversation update."), 400
        if isinstance(payload.get("title"), str):
            title = " ".join(payload["title"].split())
            if not title:
                return jsonify(error="A conversation title cannot be empty."), 400
            if len(title) > MAX_TITLE_LENGTH:
                return jsonify(error=f"Titles must be {MAX_TITLE_LENGTH} characters or fewer."), 400
            try:
                row.title = title
                db.session.commit()
            except SQLAlchemyError:
                db.session.rollback()
                current_app.logger.exception("Could not rename a saved conversation")
                return jsonify(error="Could not rename this conversation. Please try again."), 500
            return jsonify(id=row.id, title=row.title)
        if isinstance(payload.get("pinned"), bool):
            try:
                row.pinned = payload["pinned"]
                db.session.commit()
            except SQLAlchemyError:
                db.session.rollback()
                current_app.logger.exception("Could not change conversation pin status")
                return jsonify(error="Could not update this conversation. Please try again."), 500
            return jsonify(id=row.id, pinned=row.pinned)
        return jsonify(error="Enter a title or a valid pin status."), 400

    try:
        store.stage_session_delete(row)
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        current_app.logger.exception("Could not delete a saved conversation")
        return jsonify(error="Could not delete this conversation. Please try again."), 500

    current_thread = session.get("ts")
    if isinstance(current_thread, dict) and current_thread.get("db_id") == row.id:
        session.pop("ts", None)
    return jsonify(id=row.id, deleted=True)


@history_bp.route("/session/<int:session_id>/resume")
@login_required
def resume(session_id):
    row = _own_or_404(session_id)
    if row.status not in ("ACTIVE", "UNRESOLVED"):
        return redirect(url_for("history.detail", session_id=row.id))
    if row.current_node not in tree.TREE:
        abort(404, description="This saved session uses steps that are no longer available.")
    if row.status == "UNRESOLVED":
        # Restarting marks a saved session unfinished, but its last node and
        # answers are still available. Reactivate it so new answers are saved.
        row.status = "ACTIVE"
        row.completed_at = None
        db.session.commit()
    session["ts"] = store.to_ts(row)
    return redirect(url_for("troubleshoot.interview"))
