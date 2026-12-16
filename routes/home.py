from flask import Blueprint, current_app, flash, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required
from sqlalchemy.exc import SQLAlchemyError

from extensions import db
from services import brand_service, device_service, model_catalog_service
from services.i18n_service import LANGUAGE_LABELS, get_language
from models import Feedback

home_bp = Blueprint("home", __name__)
EXPERIENCE_LEVELS = ("non_tech", "beginner", "professional")
EXPERIENCE_LABELS = {
    "non_tech": "Non-technical",
    "beginner": "Beginner / some knowledge",
    "professional": "Professional technician",
}


@home_bp.route("/")
def home():
    try:
        testimonials = Feedback.query.order_by(Feedback.created_at.desc()).limit(6).all()
    except SQLAlchemyError:
        # Login must remain usable if an older database has not created this optional table yet.
        db.session.rollback()
        current_app.logger.exception("Could not load optional welcome-page testimonials")
        testimonials = []
    page_context = dict(
        devices=device_service.list_for(current_user.id) if current_user.is_authenticated else [],
        brand_choices=brand_service.choices(),
        router_brand_choices=brand_service.choices("networking"),
        router_models=brand_service.models_for("networking"),
        language_label="English",
        **model_catalog_service.context(),
    )
    if not current_user.is_authenticated:
        # Anonymous visitors get the sign-in/create-account gate on the home page.
        return render_template(
            "home.html", experience_level="beginner",
            experience_label=EXPERIENCE_LABELS["beginner"], **page_context,
        )
    experience_level = session.get("experience_level")
    if experience_level not in EXPERIENCE_LEVELS:
        experience_level = "beginner"
        session["experience_level"] = experience_level
    # Application UI language is intentionally fixed to English.
    session["onboarding_complete"] = True
    session.pop("onboarding_level_selected", None)
    return render_template(
        "home.html", experience_level=experience_level,
        experience_label=EXPERIENCE_LABELS[experience_level], **page_context,
    )


@home_bp.route("/privacy")
def privacy():
    """A short, plain-language notice anyone can read before creating an account."""
    return render_template("privacy.html")


@home_bp.route("/experience", methods=["GET", "POST"])
@login_required
def experience():
    # Onboarding is no longer a login gate. Keep this route for direct/old links,
    # but return users immediately to the conversation dashboard.
    if request.method == "POST":
        selected_level = request.form.get("experience_level", "")
        if selected_level in EXPERIENCE_LEVELS:
            session["experience_level"] = selected_level
            ts = session.get("ts")
            if ts:
                ts["experience_level"] = selected_level
                session["ts"] = ts
        return redirect(url_for("home.home"))
    return redirect(url_for("home.home"))


@home_bp.route("/language", methods=["GET", "POST"])
@login_required
def language():
    # UI language is fixed to English. Keep route as a no-op for old links.
    return redirect(url_for("home.home"))


# Practical guide for learning through a troubleshooting session.
@home_bp.route("/learn")
@login_required
def learn():
    return render_template("learning/index.html")
