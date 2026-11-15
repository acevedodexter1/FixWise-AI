import secrets

from flask import Blueprint, current_app, flash, redirect, render_template, request, session, url_for
from flask_login import current_user
from sqlalchemy.exc import SQLAlchemyError

from services import decision_tree_service as tree
from services import troubleshooting_service as store
from services import ai_service
from services import device_service
from services import knowledge_service
from services import learning_service as learning
from services import safety_service
from services import source_service
from services import symptom_service
from services import tutorial_service
from services.i18n_service import LANGUAGE_LABELS
from extensions import db
from models import Feedback
from forms import FeedbackForm

troubleshoot_bp = Blueprint("troubleshoot", __name__, url_prefix="/troubleshoot")
DEVICE_KINDS = {"laptop": "Laptop", "desktop": "Desktop PC"}  # the home page device cards
MAX_PROBLEM_LENGTH = 1000
MAX_DEVICE_BRAND_LENGTH = 60


def _back_home():
    return redirect(url_for("home.home"))


def _get_ts():
    """Current interview from the browser session. Drops the database link if it isn't this user's."""
    ts = session.get("ts")
    if ts and ts.get("db_id") and not store.owned_by(ts["db_id"], current_user):
        ts["db_id"] = None
        session["ts"] = ts
    return ts


def _feedback_status(key):
    """Return True/False for saved feedback, or None if its optional table is unavailable."""
    if not key:
        return False
    try:
        return Feedback.query.filter_by(session_key=key).first() is not None
    except SQLAlchemyError:
        db.session.rollback()
        current_app.logger.exception("Could not check troubleshooting feedback")
        return None


@troubleshoot_bp.route("", methods=["GET", "POST"])
def start():
    if request.method == "POST":
        problem = request.form.get("problem", "").strip()
        if not problem:
            return _back_home()
        if len(problem) > MAX_PROBLEM_LENGTH:
            flash(f"Please keep the problem description to {MAX_PROBLEM_LENGTH} characters or fewer.", "error")
            return _back_home()
        intake_version = request.form.get("intake_version", "")
        kind = request.form.get("device_kind", "")
        brand = request.form.get("device_brand", "").strip()
        if len(brand) > MAX_DEVICE_BRAND_LENGTH:
            flash(f"Please keep the device brand to {MAX_DEVICE_BRAND_LENGTH} characters or fewer.", "error")
            return _back_home()
        if intake_version == "pc-v1" and kind not in DEVICE_KINDS:
            flash("Choose Laptop PC or Desktop PC to continue.", "error")
            return _back_home()
        experience_level = session.get("experience_level", "beginner")
        if experience_level not in ("non_tech", "beginner", "professional"):
            experience_level = "beginner"
        language = session.get("language", "en")
        if language not in LANGUAGE_LABELS:
            language = "en"

        device = None  # only signed-in users have devices, and only their own can be chosen
        device_id = request.form.get("device_id", "")
        if current_user.is_authenticated and device_id.isdigit():
            device = device_service.get_owned(int(device_id), current_user.id)

        old = session.get("ts")
        if old and old.get("db_id") and store.owned_by(old["db_id"], current_user):
            store.mark_abandoned(old["db_id"])

        referral = safety_service.check_request(problem)  # hazards / repairs we never guide
        if referral:
            analysis = safety_service.empty_analysis("unknown")  # the AI is not called at all
            category, node = "unknown", referral
        else:
            categories = {k: v for k, v in tree.CATEGORY_LABELS.items() if k != "unknown"}
            analysis = ai_service.analyze_problem(
                problem, categories, fallback=symptom_service.detect_category,
                experience_level=experience_level, language=language,
            )
            known = knowledge_service.match_error(problem)  # a curated error beats the AI's guess
            if known and not known.get("generic"):
                analysis["category"], analysis["category_confidence"] = known["category"], None
                analysis["low_confidence"] = False
            elif known and analysis["category"] == "unknown":
                analysis["category"] = known["category"]  # a vague message only fills a gap
            if (not known or known.get("generic")) and symptom_service.is_usb_detection_problem(problem):
                analysis["category"], analysis["category_confidence"] = "usb", None
                analysis["low_confidence"] = False
            hint = request.form.get("category_hint", "")  # from the screenshot analyzer
            if analysis["category"] == "unknown" and hint in categories:
                analysis["category"] = hint  # only used when nothing else could tell
            category = analysis["category"] if analysis["category"] in tree.START_NODES else "unknown"
            node = tree.START_NODES[category]

        if kind in DEVICE_KINDS and analysis["device_type"] in ("unknown", "computer"):
            analysis["device_type"], analysis["device"] = "computer", DEVICE_KINDS[kind]

        device_info = device.snapshot() if device else None
        if not device_info and kind in DEVICE_KINDS:
            device_info = {
                "name": "",
                "type": DEVICE_KINDS[kind],
                "brand": brand,
                "model": "",
                "os": "",
                "notes": "",
            }

        db_id = None
        if current_user.is_authenticated:  # guests are not saved
            db_id = store.create_session(current_user.id, problem, category, node)
            if db_id and device:
                device_service.attach(db_id, device)
            elif db_id and device_info:
                device_service.attach_snapshot(db_id, device_info)
            if db_id and referral:
                store.mark_escalated(db_id, node)
            elif db_id:
                store.save_analysis(db_id, analysis)
        session["ts"] = {
            "problem": problem,
            "category": category,
            "node": node,
            "experience_level": experience_level,
            "language": language,
            "device_info": device_info,
            "history": [],
            "db_id": db_id,
            "feedback_key": secrets.token_urlsafe(24),
            "analysis": {
                k: analysis.get(k)
                for k in (
                    "summary", "symptoms", "possible_causes", "warning", "source", "evidence_sources",
                    "device", "device_type", "device_confidence", "category_confidence", "low_confidence",
                )
            },
        }
        return redirect(url_for("troubleshoot.interview"))
    if "ts" in session:
        return redirect(url_for("troubleshoot.interview"))
    return _back_home()


@troubleshoot_bp.route("/interview")
def interview():
    ts = _get_ts()
    if not ts:
        return _back_home()
    node = tree.get_node(ts["node"])
    done = len(ts["history"])
    total = done + tree.steps_remaining(ts["node"])
    percent = int(done / total * 100) if total else 100
    return render_template(
        "troubleshoot/interview.html",
        ts=ts,
        node=node,
        done=done,
        total=total,
        percent=percent,
        category_label=tree.CATEGORY_LABELS.get(ts["category"], ""),
        tutorial=tutorial_service.for_node(node),
        sources=source_service.for_node(node),
        experience_level=ts.get("experience_level", "beginner"),
        language=ts.get("language", "en"),
        feedback_form=FeedbackForm(),
        feedback_saved=_feedback_status(ts.get("feedback_key")),
    )


@troubleshoot_bp.route("/answer", methods=["POST"])
def answer():
    ts = _get_ts()
    if not ts:
        return _back_home()
    node = tree.get_node(ts["node"])
    choice = request.form.get("choice", "")
    history = ts["history"]
    position = len(history) + 1

    if node["type"] == "question":
        try:
            choice_index = int(choice)
        except (TypeError, ValueError):
            return redirect(url_for("troubleshoot.interview"))
        if not 0 <= choice_index < len(node["options"]):
            return redirect(url_for("troubleshoot.interview"))
        option = node["options"][choice_index]
        entry = {"text": node["text"], "answer": option["label"]}
        next_node = option["next"]
    elif node["type"] == "step":
        if choice == "fixed":
            result, next_node = node.get("fixed_label", "It worked"), node["fixed"]
        elif choice == "not_fixed":
            result, next_node = node.get("not_fixed_label", "Still not working"), node["not_fixed"]
        elif choice == "tried":
            # "I already tried this": record it and move on without repeating the step
            result, next_node = "Already tried (skipped)", node["not_fixed"]
        else:
            return redirect(url_for("troubleshoot.interview"))
        entry = {"text": node["title"], "answer": result}
    else:
        return redirect(url_for("troubleshoot.interview"))

    history.append(entry)
    ts["history"] = history
    ts["node"] = next_node
    ts["category"] = tree.category_of(next_node) or ts["category"]
    session["ts"] = ts

    if ts.get("db_id"):
        store.record_progress(ts["db_id"], position, node, entry, next_node, ts["category"])
    return redirect(url_for("troubleshoot.interview"))


@troubleshoot_bp.route("/feedback", methods=["POST"])
def feedback():
    """Accept an optional review only for this browser's resolved troubleshooting run."""
    ts = _get_ts()
    if not ts or tree.get_node(ts["node"])["type"] != "resolved":
        return _back_home()
    key = ts.get("feedback_key")
    if not isinstance(key, str) or not key:
        return redirect(url_for("troubleshoot.interview"))
    feedback_status = _feedback_status(key)
    if feedback_status is True:
        return redirect(url_for("troubleshoot.interview"))
    if feedback_status is None:
        flash("Feedback is temporarily unavailable. You can continue without it.", "error")
        return redirect(url_for("troubleshoot.interview"))

    form = FeedbackForm()
    if not form.validate_on_submit():
        flash("Choose a star rating from 1 to 5 and try again.", "error")
        return redirect(url_for("troubleshoot.interview"))
    try:
        rating = int(form.rating.data)
        if rating not in range(1, 6):
            raise ValueError("rating out of range")
        db.session.add(Feedback(
            session_key=key,
            rating=rating,
            comment=(form.comment.data or "").strip(),
        ))
        db.session.commit()
        flash("Thanks for sharing your feedback.", "ok")
    except Exception:
        db.session.rollback()
        flash("We could not save your feedback right now. You can continue without it.", "error")
    return redirect(url_for("troubleshoot.interview"))


@troubleshoot_bp.route("/restart", methods=["POST"])  # changes session/DB state, so POST + CSRF only
def restart():
    ts = session.get("ts")
    if ts and not ts.get("db_id") and tree.get_node(ts["node"])["type"] in ("resolved", "escalate"):
        return save_and_restart()  # a finished, unsaved session is saved (or the guest is sent to log in) first
    ts = session.pop("ts", None)
    if ts and ts.get("db_id") and store.owned_by(ts["db_id"], current_user):
        store.mark_abandoned(ts["db_id"])
    return _back_home()


@troubleshoot_bp.route("/save-and-restart", methods=["GET", "POST"])
def save_and_restart():
    # GET never changes anything: it is only where login/register send people back to (?next=).
    # Saving and clearing the session happens on POST (with CSRF token).
    ts = session.get("ts")
    if not ts:
        return _back_home()
    if not current_user.is_authenticated:
        return redirect(url_for("auth.login", next=url_for("troubleshoot.save_and_restart")))
    if request.method == "GET":
        if tree.get_node(ts["node"])["type"] in ("resolved", "escalate") and not ts.get("db_id"):
            flash("You're signed in. Use the button below to save this session and start another.", "ok")
        return redirect(url_for("troubleshoot.interview"))
    if ts.get("db_id"):
        return restart()

    db_id = store.save_guest_session(current_user.id, ts)
    if not db_id:
        flash("We couldn't save this session. Your answers are still here; please try again.", "error")
        return redirect(url_for("troubleshoot.interview"))

    session.pop("ts", None)
    flash("Your troubleshooting session and answers were saved. You can start another issue now.", "ok")
    return _back_home()



@troubleshoot_bp.route("/teach", methods=["POST"])
def teach():
    ts = _get_ts()
    if not ts:
        return _back_home()
    node = tree.get_node(ts["node"])
    if node["type"] not in ("resolved", "escalate"):
        return redirect(url_for("troubleshoot.interview"))

    default_level = {"non_tech": "non_tech", "beginner": "beginner", "professional": "technical"}.get(
        ts.get("experience_level"), "beginner"
    )
    level = request.form.get("level", default_level)
    if level not in learning.LEVELS:
        level = "beginner"

    made = session.get("lessons_made", 0)  # protects the free AI limit
    lesson, source = learning.get_lesson(
        ts.get("db_id"), level, ts["problem"], ts["history"], node,
        allow_ai=made < learning.MAX_AI_LESSONS_PER_VISIT,
        language=ts.get("language", "en"),
        category=ts.get("category"),
    )
    if source == "ai":
        session["lessons_made"] = made + 1

    return render_template(
        "learning/teach_me.html",
        ts=ts, lesson=lesson, source=source, level=level,
        category_label=tree.CATEGORY_LABELS.get(ts["category"], ""),
    )
