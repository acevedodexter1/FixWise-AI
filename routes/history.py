from flask import Blueprint, abort, redirect, render_template, session, url_for
from flask_login import current_user, login_required

from extensions import db
from models import TroubleshootingSession
from services import decision_tree_service as tree
from services import device_service
from services import troubleshooting_service as store

history_bp = Blueprint("history", __name__, url_prefix="/dashboard")

STATUS_LABELS = {
    "ACTIVE": "In progress",
    "RESOLVED": "Resolved",
    "ESCALATED": "Professional help recommended",
    "UNRESOLVED": "Not finished",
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
        node=node,
        timeline=row.timeline(),
        outcome=outcome,
        status_labels=STATUS_LABELS,
        category_label=tree.CATEGORY_LABELS.get(row.category, row.category),
    )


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
