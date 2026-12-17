"""Admin dashboard and controls. Admins are made with `python make_admin.py <email>`."""
from functools import wraps

from flask import Blueprint, abort, flash, make_response, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from forms import AdminConfirmForm, AdminFileForm, LoginForm
from services import admin_control_service as controls
from services import admin_service
from services import decision_tree_service as tree

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not current_user.is_admin:
            abort(404)  # not 403: do not advertise that an admin area exists
        return view(*args, **kwargs)

    return login_required(wrapped)


def _page_number():
    return max(request.args.get("page", 1, type=int) or 1, 1)


def _private(html):
    response = make_response(html)
    response.headers["Cache-Control"] = "no-store"  # these pages list other people's problems and emails
    return response


def _confirm_form():
    return AdminConfirmForm()


@admin_bp.route("/login", methods=["GET"])
def login():
    """Dedicated sign-in page for administrators.

    It reuses the normal login form and authentication, then continues to
    the admin dashboard. Non-admins are still refused by admin_required.
    """
    if current_user.is_authenticated and current_user.is_admin:
        return redirect(url_for("admin.dashboard"))
    form = LoginForm()
    return render_template("admin/login.html", form=form, next_url=url_for("admin.dashboard"))


def _refuse(exc):
    flash(str(exc), "error")


@admin_bp.route("")
@admin_required
def dashboard():
    return _private(render_template("admin/dashboard.html", stats=admin_service.overview()))


@admin_bp.route("/users")
@admin_required
def users():
    search = request.args.get("q", "").strip()[:100]
    pagination, counts = admin_service.users_page(_page_number(), search)
    return _private(render_template(
        "admin/users.html", pagination=pagination, counts=counts, search=search,
        confirm_form=_confirm_form(),
    ))


@admin_bp.route("/users/<int:user_id>/role", methods=["POST"])
@admin_required
def set_user_role(user_id):
    form = _confirm_form()
    if not form.validate_on_submit():
        abort(400)
    try:
        changed = controls.set_user_role(user_id, request.form.get("role", ""), current_user.id)
    except controls.ControlError as error:
        _refuse(error)
    else:
        flash("Role updated." if changed else "That account already had this role.", "ok")
    return redirect(url_for("admin.users"))


@admin_bp.route("/sessions")
@admin_required
def sessions():
    status = request.args.get("status", "")
    category = request.args.get("category", "")
    pagination = admin_service.sessions_page(_page_number(), status, category)
    return _private(render_template(
        "admin/reports.html",
        pagination=pagination,
        status=status,
        category=category,
        statuses=admin_service.STATUS_LABELS,
        categories={k: v for k, v in tree.CATEGORY_LABELS.items()},
        confirm_form=_confirm_form(),
    ))


@admin_bp.route("/feedback")
@admin_required
def feedback_page():
    pagination, summary = admin_service.feedback_page(_page_number())
    return _private(render_template(
        "admin/feedback.html", pagination=pagination, summary=summary,
    ))


@admin_bp.route("/sessions/<int:session_id>/close", methods=["POST"])
@admin_required
def close_session(session_id):
    if not _confirm_form().validate_on_submit():
        abort(400)
    try:
        controls.close_session(session_id, current_user.id)
    except controls.ControlError as error:
        _refuse(error)
    else:
        flash("Session closed and marked as not finished.", "ok")
    return redirect(url_for("admin.sessions"))


@admin_bp.route("/sessions/<int:session_id>/delete", methods=["POST"])
@admin_required
def delete_session(session_id):
    if not _confirm_form().validate_on_submit():
        abort(400)
    try:
        controls.delete_session(session_id, current_user.id)
    except controls.ControlError as error:
        _refuse(error)
    else:
        flash("Session and its transcript were deleted.", "ok")
    return redirect(url_for("admin.sessions"))


@admin_bp.route("/knowledge")
@admin_required
def knowledge():
    return _private(render_template("admin/categories.html", rows=admin_service.knowledge_summary()))


@admin_bp.route("/knowledge/<category>")
@admin_required
def decision_tree(category):
    nodes = admin_service.outline(category)
    if nodes is None:
        abort(404)
    return _private(render_template(
        "admin/decision_trees.html", category=category, label=tree.CATEGORY_LABELS[category], nodes=nodes,
    ))


@admin_bp.route("/error-cases")
@admin_required
def error_cases():
    return _private(render_template("admin/error_cases.html", cases=admin_service.error_cases()))


@admin_bp.route("/knowledge/files")
@admin_required
def knowledge_files():
    return _private(render_template("admin/knowledge_files.html", files=controls.editable_files()))


@admin_bp.route("/knowledge/files/<key>", methods=["GET", "POST"])
@admin_required
def knowledge_editor(key):
    entry = controls.file_details(key)
    if entry is None:
        abort(404)
    form = AdminFileForm()
    if form.validate_on_submit():
        try:
            label = controls.save_file(key, form.content.data, current_user.id)
        except controls.ControlError as error:
            _refuse(error)
        else:
            flash(f"Saved {label}. The change is live now.", "ok")
            return redirect(url_for("admin.knowledge_files"))
    elif request.method == "GET":
        form.content.data = entry["content"]
    return _private(render_template("admin/knowledge_editor.html", entry=entry, form=form))


@admin_bp.route("/ai")
@admin_required
def ai_settings():
    return _private(render_template(
        "admin/ai_settings.html", ai=admin_service.ai_settings(), stats=admin_service.overview(),
        confirm_form=_confirm_form(),
    ))


@admin_bp.route("/ai/toggle", methods=["POST"])
@admin_required
def ai_toggle():
    form = _confirm_form()
    if not form.validate_on_submit():
        abort(400)
    enabled = request.form.get("enabled") == "1"
    controls.set_ai_enabled(enabled, current_user.id)
    flash("AI paused. Local keyword matching stays active." if not enabled else "AI enabled again.", "ok")
    return redirect(url_for("admin.ai_settings"))


@admin_bp.route("/ai/retry", methods=["POST"])
@admin_required
def ai_retry():
    if not _confirm_form().validate_on_submit():
        abort(400)
    controls.retry_ai(current_user.id)
    flash("AI cooldown cleared. The next request will try the provider again.", "ok")
    return redirect(url_for("admin.ai_settings"))


@admin_bp.route("/audit")
@admin_required
def audit():
    return _private(render_template("admin/audit.html", pagination=controls.audit_page(_page_number())))
