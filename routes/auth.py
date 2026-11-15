import hashlib
import hmac
import smtplib
from email.message import EmailMessage

from flask import Blueprint, current_app, flash, redirect, render_template, request, session, url_for
from flask import make_response
from flask_login import current_user, login_required, login_user, logout_user
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from extensions import db
from forms import ChangePasswordForm, ForgotPasswordForm, LoginForm, RegisterForm, ResetPasswordForm
from models.user import User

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
    # Only allow paths on this site (prevents redirecting users to other websites)
    if target and target.startswith("/") and not target.startswith("//"):
        return target
    return url_for("home.home")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("home.home"))
    form = RegisterForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        if User.query.filter_by(email=email).first():
            form.email.errors = list(form.email.errors) + ["That email is already registered."]
        else:
            user = User(name=form.name.data.strip(), email=email)
            user.set_password(form.password.data)
            db.session.add(user)
            db.session.commit()
            login_user(user)
            next_target = _safe_next(request.args.get("next"))
            if next_target == url_for("home.home"):
                # A guest may have completed onboarding before signing up. New accounts
                # must choose their own preferences on the welcome screen.
                for key in ("onboarding_complete", "onboarding_level_selected", "experience_level", "language"):
                    session.pop(key, None)
            flash(f"Welcome, {user.name}! Your account is ready.", "ok")
            return redirect(next_target)
    return render_template("auth/register.html", form=form)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("home.home"))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.strip().lower()).first()
        if user and user.check_password(form.password.data):
            login_user(user)
            return redirect(_safe_next(request.args.get("next")))
        flash("Wrong email or password.", "error")
    return render_template("auth/login.html", form=form)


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


@auth_bp.route("/logout", methods=["POST"])  # POST + CSRF: a link/image on another site must not log users out
def logout():
    logout_user()
    flash("You have been logged out.", "ok")
    return redirect(url_for("home.home"))
