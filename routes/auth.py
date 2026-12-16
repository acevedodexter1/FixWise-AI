import hashlib
import hmac
import secrets
import smtplib
from email.message import EmailMessage
from urllib.parse import urlsplit

from flask import Blueprint, current_app, flash, redirect, render_template, request, session, url_for
from flask import make_response
from flask_login import current_user, login_required, login_user, logout_user
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from extensions import db
from forms import ChangePasswordForm, ForgotPasswordForm, LoginForm, RegisterForm, ResetPasswordForm
from models.user import User
from services import google_auth_service as google

auth_bp = Blueprint("auth", __name__)
_RESET_SALT = "alalai-password-reset-v1"
_RESET_MAX_AGE = 3600


def _reset_serializer():
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt=_RESET_SALT)


def _send_reset_email(user, token):
    cfg = current_app.config
    host = cfg.get("PUBLIC_BASE_URL", "").strip().rstrip("/")
    if not host:
        current_app.logger.error("Password reset email is not configured (set PUBLIC_BASE_URL).")
        return False
    reset_url = f"{host}{url_for('auth.reset_password', token=token)}"
    sender = cfg.get("MAIL_DEFAULT_SENDER") or cfg.get("SMTP_USER")
    if not cfg.get("SMTP_HOST") or not sender:
        current_app.logger.error("Password reset email is not configured (set SMTP_HOST and MAIL_DEFAULT_SENDER).")
        return False

    message = EmailMessage()
    message["Subject"] = "Reset your alalAI password"
    message["From"] = sender
    message["To"] = user.email
    message.set_content(
        "A password reset was requested for your alalAI account.\n\n"
        f"Use this link within one hour to choose a new password:\n{reset_url}\n\n"
        "If you did not request this, you can ignore this email."
    )
    try:
        port = int(cfg.get("SMTP_PORT") or 587)
        timeout = 10
        if cfg.get("SMTP_USE_SSL"):
            with smtplib.SMTP_SSL(cfg["SMTP_HOST"], port, timeout=timeout) as smtp:
                if cfg.get("SMTP_USER"):
                    smtp.login(cfg["SMTP_USER"], cfg.get("SMTP_PASSWORD", ""))
                smtp.send_message(message)
        else:
            with smtplib.SMTP(cfg["SMTP_HOST"], port, timeout=timeout) as smtp:
                smtp.starttls()
                if cfg.get("SMTP_USER"):
                    smtp.login(cfg["SMTP_USER"], cfg.get("SMTP_PASSWORD", ""))
                smtp.send_message(message)
        return True
    except (OSError, smtplib.SMTPException, ValueError):
        current_app.logger.exception("Could not send a password reset email")
        return False


def _password_fingerprint(user):
    return hashlib.sha256(user.password_hash.encode("utf-8")).hexdigest()


def _safe_next(target):
    # Only allow ordinary paths on this site. A backslash can be normalized as a slash
    # by some browsers, so "/\evil.com" must be rejected just like "//evil.com".
    if (
        target
        and target.startswith("/")
        and not target.startswith("//")
        and "\\" not in target
        and not any(ord(char) < 32 for char in target)
    ):
        return target
    return url_for("home.home")


def _local_login_enabled():
    return bool(current_app.config.get("LOCAL_LOGIN_ENABLED", True))


def _set_default_conversation_preferences():
    """Give every authenticated user a ready conversation immediately.

    Experience and language remain session preferences, but they no longer block
    entry to the application behind a mandatory onboarding wizard.
    """
    session.setdefault("experience_level", "beginner")
    session.setdefault("language", "en")
    session["onboarding_complete"] = True
    session.pop("onboarding_level_selected", None)


def _google_callback_uri():
    """Use the configured public origin for OAuth, falling back to the request host."""
    public_base = str(current_app.config.get("PUBLIC_BASE_URL") or "").strip().rstrip("/")
    if public_base:
        return public_base + url_for("auth.google_callback")
    return url_for("auth.google_callback", _external=True)


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("home.home"))
    if not _local_login_enabled():
        flash("Use your Google account to sign in.", "error")
        return redirect(url_for("auth.login", next=request.args.get("next")))
    form = RegisterForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        if not google.is_allowed_email(email):
            form.email.errors = list(form.email.errors) + [
                "Use an approved email account: " + google.domain_labels() + ".",
            ]
        elif User.query.filter_by(email=email).first():
            form.email.errors = list(form.email.errors) + ["That email is already registered."]
        else:
            user = User(name=form.name.data.strip(), email=email)
            user.set_password(form.password.data)
            db.session.add(user)
            db.session.commit()
            login_user(user)
            next_target = _safe_next(request.args.get("next"))
            _set_default_conversation_preferences()
            flash(f"Welcome, {user.name}! Your account is ready.", "ok")
            return redirect(next_target)
    return render_template(
        "auth/register.html", form=form, domain_label=google.domain_labels(),
        google_ready=google.configured(), local_login=_local_login_enabled(),
    )


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated and request.method == "GET":
        return redirect(url_for("home.home"))
    # A POST is allowed while signed in so an account can be switched explicitly.
    form = LoginForm()
    if form.validate_on_submit():
        if not _local_login_enabled():
            flash("Use your Google account to sign in.", "error")
            return redirect(url_for("auth.login", next=request.args.get("next")))
        email = form.email.data.strip().lower()
        user = User.query.filter_by(email=email).first()
        if user and not google.is_allowed_email(email):
            flash("This account cannot sign in with a password. Please use an approved email account.", "error")
        elif user and user.check_password(form.password.data):
            login_user(user)
            _set_default_conversation_preferences()
            target = _safe_next(request.args.get("next"))
            if user.is_admin and target == url_for("home.home"):
                # Admins land in the control panel; they can still open the
                # user site from the "View user site" link in the sidebar.
                target = url_for("admin.dashboard")
            return redirect(target)
        else:
            flash("Wrong email or password.", "error")
    return render_template(
        "auth/login.html", form=form,
        google_ready=google.configured(),
        local_login=_local_login_enabled(),
        domain_label=google.domain_labels(),
    )


@auth_bp.route("/auth/google")
def google_login():
    if current_user.is_authenticated:
        return redirect(url_for("home.home"))
    if not google.configured():
        if current_app.config.get("DEBUG"):
            flash(
                "Google sign-in is not set up yet. Set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET "
                "in .env, then restart the app. The password fallback is temporary.",
                "error",
            )
        else:
            flash(
                "Google sign-in is not available yet. Sign in with your email and password instead.",
                "error",
            )
        return redirect(url_for("auth.login", next=request.args.get("next")))
    public_base = str(current_app.config.get("PUBLIC_BASE_URL") or "").strip().rstrip("/")
    if public_base:
        parsed_base = urlsplit(public_base)
        if parsed_base.scheme not in ("http", "https") or not parsed_base.netloc:
            flash("Google sign-in is misconfigured: PUBLIC_BASE_URL must be an http(s) origin.", "error")
            return redirect(url_for("auth.login"))
        if request.host.lower() != parsed_base.netloc.lower():
            return redirect(public_base + url_for(
                "auth.google_login", next=_safe_next(request.args.get("next")),
            ))

    state = secrets.token_urlsafe(32)
    session["google_oauth_state"] = state
    session["google_oauth_next"] = _safe_next(request.args.get("next"))
    try:
        target = google.authorize_url(state, _google_callback_uri())
    except google.GoogleAuthError as error:
        flash(str(error), "error")
        return redirect(url_for("auth.login"))
    response = make_response(redirect(target))
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


@auth_bp.route("/auth/google/callback")
def google_callback():
    expected = session.pop("google_oauth_state", "")
    next_target = session.pop("google_oauth_next", None)
    provided = request.args.get("state", "")
    if not expected or not hmac.compare_digest(provided, expected):
        flash("That sign-in request expired or was changed. Please try again.", "error")
        return redirect(url_for("auth.login"))
    if request.args.get("error") or not request.args.get("code"):
        flash("Google sign-in was cancelled or did not complete.", "error")
        return redirect(url_for("auth.login"))
    try:
        identity = google.profile_from_code(
            request.args["code"], _google_callback_uri()
        )
    except google.GoogleAuthError as error:
        flash(str(error), "error")
        return redirect(url_for("auth.login"))

    user = User.query.filter_by(email=identity["email"]).first()
    if user is None:
        user = User(name=identity["name"], email=identity["email"])
        user.set_password(secrets.token_urlsafe(32))  # no usable password: Google is the identity
        db.session.add(user)
        db.session.commit()
    elif not user.name:
        user.name = identity["name"]
        db.session.commit()
    login_user(user)
    _set_default_conversation_preferences()
    target = _safe_next(next_target)
    if user.is_admin and target == url_for("home.home"):
        target = url_for("admin.dashboard")
    flash(f"Welcome, {user.name}!", "ok")
    response = make_response(redirect(target))
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


@auth_bp.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    if current_user.is_authenticated:
        return redirect(url_for("home.home"))
    form = ForgotPasswordForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        user = User.query.filter_by(email=email).first()
        if user:
            token = _reset_serializer().dumps({"uid": user.id, "pw": _password_fingerprint(user)})
            _send_reset_email(user, token)
        # Same message either way, including mail delivery failures, to prevent account discovery.
        flash("If an account uses that email, a password reset link will be sent shortly.", "ok")
        return redirect(url_for("auth.forgot_password"))
    return render_template("auth/forgot_password.html", form=form)


@auth_bp.route("/reset-password/<token>", methods=["GET", "POST"])
def reset_password(token):
    if current_user.is_authenticated:
        return redirect(url_for("home.home"))
    form = ResetPasswordForm()
    try:
        payload = _reset_serializer().loads(token, max_age=_RESET_MAX_AGE)
        user = db.session.get(User, int(payload.get("uid", 0))) if isinstance(payload, dict) else None
        if not user or not hmac.compare_digest(str(payload.get("pw", "")), _password_fingerprint(user)):
            raise BadSignature("Reset token is no longer valid")
    except (BadSignature, SignatureExpired, TypeError, ValueError):
        flash("That password reset link is invalid or has expired. Request a new one.", "error")
        return redirect(url_for("auth.forgot_password"))

    if form.validate_on_submit():
        user.set_password(form.password.data)
        db.session.commit()
        flash("Your password has been reset. You can now log in.", "ok")
        return redirect(url_for("auth.login"))
    response = make_response(render_template("auth/reset_password.html", form=form))
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Cache-Control"] = "no-store"
    return response


@auth_bp.route("/account/password", methods=["GET", "POST"])
@login_required
def change_password():
    form = ChangePasswordForm()
    if form.validate_on_submit():
        if not current_user.check_password(form.current_password.data):
            form.current_password.errors = ["Current password is incorrect."]
        else:
            current_user.set_password(form.password.data)
            db.session.commit()
            flash("Your password has been changed.", "ok")
            return redirect(url_for("home.home"))
    return render_template("auth/change_password.html", form=form)


@auth_bp.route("/account/profile")
@login_required
def profile():
    return render_template("auth/profile.html")


@auth_bp.route("/profile")
def profile_alias():
    return redirect(url_for("auth.profile"))


@auth_bp.route("/account/settings")
@login_required
def settings():
    return render_template("auth/settings.html")


@auth_bp.route("/settings")
def settings_alias():
    return redirect(url_for("auth.settings"))


@auth_bp.route("/help")
def help_page():
    return render_template("help.html")


@auth_bp.route("/logout", methods=["POST"])  # POST + CSRF: a link/image on another site must not log users out
def logout():
    logout_user()
    flash("You have been logged out.", "ok")
    return redirect(url_for("home.home"))
