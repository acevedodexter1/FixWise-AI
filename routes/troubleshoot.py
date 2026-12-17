import secrets
from io import BytesIO

from flask import (
    Blueprint, abort, current_app, flash, jsonify, redirect, render_template, request,
    send_file, session, url_for,
)
from flask_login import current_user, login_required
from sqlalchemy.exc import SQLAlchemyError

from services import decision_tree_service as tree
from services import troubleshooting_service as store
from services import ai_service
from services import attachment_service
from services import brand_service
from services import conversation_service
from services import device_service
from services import knowledge_service
from services import learning_service as learning
from services import reference_service
from services import safety_service
from services import screenshot_service
from services import symptom_service
from services import tutorial_service
from services.i18n_service import detect_language
from extensions import db
from models import Feedback
from forms import FeedbackForm

troubleshoot_bp = Blueprint("troubleshoot", __name__, url_prefix="/troubleshoot")
DEVICE_KINDS = {"laptop": "Laptop", "desktop": "Desktop PC", "router": "Router / Wi-Fi"}  # the home page device cards
WORKSPACE_DEVICE_KINDS = {
    **DEVICE_KINDS,
    "all-in-one": "All-in-one",
    "other": "Other computer",
}
MAX_PROBLEM_LENGTH = 1000
MAX_REPLY_LENGTH = 500
MAX_DEVICE_BRAND_LENGTH = 60
MAX_DEVICE_MODEL_LENGTH = 80


class UnrelatedTroubleshootingImage(ValueError):
    """An uploaded image was confirmed not to show a supported troubleshooting issue."""


class ImageScopeUnavailable(RuntimeError):
    """The uploaded image could not be checked for troubleshooting relevance."""

# A router card must not turn a blank or unrelated description into a network session.
_ROUTER_PROBLEM_TERMS = (
    "wifi", "wi-fi", "wi fi", "internet", "network", "router", "modem", "hotspot",
    "access point", "extender", "ethernet", "connection", "connect", "online",
    "website", "browser", "signal", "dns", "lan", "wan",
    # Local wording: an explicit Router card should still work in Tagalog/Bisaya.
    "konek", "koneksyon", "koneksiyon", "makakonekta", "walang net", "walay net",
    "walang internet", "walay internet", "mabagal ang internet", "hinay ang internet",
)
_UNSUPPORTED_CONVERSATION_TERMS = (
    "smartphone", "android phone", "android device", "iphone", "ipad",
    "ios device", "mobile phone", "cellphone", "printer", "inkjet",
)


def _describes_router_problem(text):
    lower = (text or "").lower()
    return any(term in lower for term in _ROUTER_PROBLEM_TERMS)


def _attachment_context(items, problem, categories, language):
    """Read relevant attached images and reject ones that cannot be safely scoped."""
    if not items:
        return ""
    if not ai_service.ai_available():
        raise ImageScopeUnavailable
    parts = []
    for item in items:
        try:
            analysis = screenshot_service.read_with_ai(
                (item["mime_type"], item["data"]), problem, categories, language,
            )
            if analysis.get("is_troubleshooting_image") is False:
                raise UnrelatedTroubleshootingImage
            if analysis.get("is_troubleshooting_image") is not True:
                raise ImageScopeUnavailable
            piece = " ".join(str(part).strip() for part in (
                analysis.get("error_text"), analysis.get("summary"),
            ) if part)
            if piece:
                parts.append(piece[:400])
        except (UnrelatedTroubleshootingImage, ImageScopeUnavailable):
            raise
        except Exception as exc:
            current_app.logger.warning("Could not verify an attached image's troubleshooting scope")
            raise ImageScopeUnavailable from exc
    return " | ".join(parts)[:800]


def _scope_notice(language, image=False):
    if image:
        messages = {
            "tl": "Hindi mukhang tungkol sa computer o Wi-Fi troubleshooting ang image na ito. Mag-upload ng kaugnay na screenshot o alisin ito at ilarawan ang problema.",
            "ceb": "Dili murag may kalabotan sa computer o Wi-Fi troubleshooting ang hulagway. Pag-upload og may kalabotang screenshot o tangtanga kini ug ihulagway ang problema.",
        }
        return messages.get(language, "This image does not appear to show a supported computer or Wi-Fi troubleshooting issue. Upload a relevant screenshot or remove it and describe the problem.")
    messages = {
        "tl": "Para sa laptop, desktop PC, at Wi-Fi/router troubleshooting ang alalAI. Hindi sakop ang ibang paksa gaya ng recipes. Ano ang problema sa device mo?",
        "ceb": "Para sa laptop, desktop PC, ug Wi-Fi/router troubleshooting ang alalAI. Dili sakop ang ubang hilisgutan sama sa mga resipe. Unsa ang problema sa imong device?",
    }
    return messages.get(language, "alalAI helps with laptop, desktop PC, and Wi-Fi/router troubleshooting, not unrelated topics like recipes. What is happening with your device?")


def _inline_notice(message):
    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return jsonify({"notice": message})
    flash(message, "error")
    return _back_home()


def _back_home():
    return redirect(url_for("home.home"))


def _get_ts():
    """Current interview from the browser session, never another user's saved row."""
    ts = session.get("ts")
    if ts and ts.get("db_id") and not store.owned_by(ts["db_id"], current_user):
        ts.pop("db_id", None)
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


def _node_or_none(ts):
    """A saved row can point at a removed decision-tree node; do not let that 500."""
    try:
        return tree.get_node(ts["node"])
    except KeyError:
        return None


def _stale_session():
    session.pop("ts", None)
    flash("This session can no longer continue because its saved steps are unavailable. Please start again.", "error")
    return _back_home()


def _state_is_current(ts):
    """Reject an answer from an old tab without breaking token-less scripted clients."""
    posted_node = request.form.get("expected_node")
    posted_revision = request.form.get("revision")
    if posted_node is None and posted_revision is None:
        return True
    return (
        posted_node == ts.get("node")
        and posted_revision == str(ts.get("revision", 0))
    )


def _bump_revision(ts):
    try:
        ts["revision"] = int(ts.get("revision", 0)) + 1
    except (TypeError, ValueError):
        ts["revision"] = 1


def _refer_mid_session(ts, referral):
    """Stop the guided steps immediately when a new reply reveals a hazard."""
    ts["node"] = referral
    ts["category"] = "unknown"
    ts.pop("reply_draft", None)
    _bump_revision(ts)
    session["ts"] = ts
    if ts.get("db_id"):
        store.mark_escalated(ts["db_id"], referral)


def _advance_answer(ts, node, choice, reply_text=None):
    history = list(ts["history"])
    position = len(history) + 1

    if node["type"] == "question":
        try:
            choice_index = int(choice)
        except (TypeError, ValueError):
            return False
        if not 0 <= choice_index < len(node["options"]):
            return False
        option = node["options"][choice_index]
        entry = {"text": node["text"], "answer": option["label"], "node_id": ts["node"]}
        next_node = option["next"]
    elif node["type"] == "step":
        if choice == "fixed":
            result, next_node = node.get("fixed_label", "It worked"), node["fixed"]
        elif choice == "not_fixed":
            result, next_node = node.get("not_fixed_label", "Still not working"), node["not_fixed"]
        elif choice == "tried":
            result, next_node = "Already tried (skipped)", node["not_fixed"]
        else:
            return False
        entry = {"text": node["title"], "answer": result, "node_id": ts["node"]}
    else:
        return False

    if reply_text:
        entry["reply_text"] = reply_text
    # The brand gate was answered by the device selector, so never ask it again.
    next_node = tree.resolve_brand_gate(next_node, ts.get("brand_key"))
    next_category = tree.category_of(next_node) or ts["category"]

    # Persist first. A DB failure must not leave the browser ahead of the saved history.
    if ts.get("db_id") and not store.record_progress(
        ts["db_id"], position, node, entry, next_node, next_category
    ):
        # None means persistence failed (different from an invalid choice, False).
        return None

    for old_reply in history[:-1]:
        old_reply.pop("reply_text", None)
    history.append(entry)
    ts.pop("reply_draft", None)
    ts["history"] = history
    ts["node"] = next_node
    ts["category"] = next_category
    _bump_revision(ts)
    session["ts"] = ts
    return True


@troubleshoot_bp.route("", methods=["GET", "POST"])
@login_required
def start():
    if request.method == "POST":
        problem = request.form.get("problem", "").strip()
        if not problem:
            return _back_home()
        if len(problem) > MAX_PROBLEM_LENGTH:
            flash(f"Please keep the problem description to {MAX_PROBLEM_LENGTH} characters or fewer.", "error")
            return _back_home()
        referral = safety_service.check_request(problem)
        if conversation_service.is_greeting_only(problem) and not any(
            upload and upload.filename for upload in request.files.getlist("attachments")
        ):
            greeting = "Hi! Tell me what's happening with your device, and I'll help you troubleshoot it."
            language = detect_language(problem, fallback="en")
            if language == "tl":
                greeting = "Kumusta! Matutulungan kitang mag-troubleshoot ng laptop, desktop PC, o Wi-Fi/router. Ano ang nangyayari sa device mo?"
            elif language == "ceb":
                greeting = "Kumusta! Makatabang ko sa pag-troubleshoot sa laptop, desktop PC, o Wi-Fi/router. Unsa ang problema sa imong device?"
            if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                # The React composer submits in the background; reply inline so the
                # greeting is visible instead of being consumed by the fetch redirect.
                return jsonify({"greeting": greeting, "redirect": url_for("home.home")})
            flash(greeting, "ok")
            return _back_home()
        conversation_mode = request.form.get("intake_version", "") == "conversation-v1"
        language = detect_language(problem, fallback="en")
        if not referral and conversation_service.is_obviously_off_topic(problem):
            return _inline_notice(_scope_notice(language))
        if conversation_mode and any(term in problem.lower() for term in _UNSUPPORTED_CONVERSATION_TERMS):
            return _inline_notice(
                "This version currently supports computer and router troubleshooting. Smartphone and printer support is limited."
            )
        attachment_items, attachment_error = attachment_service.collect(
            request.files.getlist("attachments")
        )
        if attachment_error:
            flash(attachment_error, "error")
            return _back_home()
        intake_version = request.form.get("intake_version", "")
        kind = request.form.get("device_kind", "").strip()
        kind_labels = WORKSPACE_DEVICE_KINDS if conversation_mode else DEVICE_KINDS
        is_router = kind == "router"
        # Router fields have their own names so a laptop brand/model can never be
        # submitted for a router, even when JavaScript is unavailable.
        if is_router:
            # The new studio form uses dedicated router fields. Older clients and
            # scripted posts may still send the generic names, so accept both.
            brand = (request.form.get("router_brand") or request.form.get("device_brand") or "").strip()
            model = (request.form.get("router_model") or request.form.get("device_model") or "").strip()
        else:
            brand = request.form.get("device_brand", "").strip()
            model = request.form.get("device_model", "").strip()

        # A referral is safety-first: it must never be held hostage by a missing brand
        # or model. Normal troubleshooting still requires both fields below.
        if not referral:
            if len(brand) > MAX_DEVICE_BRAND_LENGTH:
                flash(f"Please keep the device brand to {MAX_DEVICE_BRAND_LENGTH} characters or fewer.", "error")
                return _back_home()
            if len(model) > MAX_DEVICE_MODEL_LENGTH:
                flash(f"Please keep the device model to {MAX_DEVICE_MODEL_LENGTH} characters or fewer.", "error")
                return _back_home()
        if not referral and not conversation_mode:
            if intake_version == "pc-v1" and kind not in DEVICE_KINDS:
                flash("Choose Laptop PC, Desktop PC or Router / Wi-Fi to continue.", "error")
                return _back_home()
            if is_router and not _describes_router_problem(problem):
                flash("Describe the Wi-Fi or router problem first, for example: no internet or Wi-Fi will not connect.", "error")
                return _back_home()
        experience_level = session.get("experience_level", "beginner")
        if experience_level not in ("non_tech", "beginner", "professional"):
            experience_level = "beginner"
        # Conversation language is detected per session from the user's message.
        # It must not change the application UI language.
        language = detect_language(problem, fallback="en")

        device = None  # only signed-in users have devices, and only their own can be chosen
        device_id = request.form.get("device_id", "")
        # Saved devices are computers. A router session always uses the brand/model entered here.
        if not referral and not is_router and current_user.is_authenticated and device_id.isdigit():
            device = device_service.get_owned(int(device_id), current_user.id)

        # The device selector is required before troubleshooting. A saved device already
        # carries a brand and model, so its owner does not have to retype them; anything
        # missing on the saved record must still be supplied on this form.
        saved_brand = (device.brand or "").strip() if device else ""
        saved_model = (device.model or "").strip() if device else ""
        if referral:
            brand_key = brand_service.GENERAL
            model_value = ""
        elif conversation_mode:
            brand_key = brand_service.normalize(saved_brand or brand, "networking" if is_router else None)
            if not brand_key:
                brand_key = brand_service.GENERAL
            model_value = saved_model or model or "Not provided"
        else:
            # Router brands live in their own catalog; a laptop brand cannot leak into a router session.
            brand_key = brand_service.normalize(saved_brand or brand, "networking" if is_router else None)
            if not brand_key:
                flash(
                    "Choose a router brand from the list before troubleshooting." if is_router
                    else "Choose a device brand from the list before troubleshooting.",
                    "error",
                )
                return _back_home()
            model_value = saved_model or model
            if not model_value:
                flash(
                    "Enter the router model before troubleshooting." if is_router
                    else "Enter the device model before troubleshooting.",
                    "error",
                )
                return _back_home()
        if saved_brand:
            brand_label = saved_brand
        elif (
            conversation_mode and brand and brand_key == brand_service.GENERAL
            and device_service.clean_brand(brand)
        ):
            brand_label = device_service.clean_brand(brand)
        else:
            brand_label = brand_service.label(brand_key)

        if referral:
            analysis = safety_service.empty_analysis("unknown")  # the AI is not called at all
            category, node = "unknown", referral
        else:
            categories = {k: v for k, v in tree.CATEGORY_LABELS.items() if k != "unknown"}
            try:
                image_context = _attachment_context(attachment_items, problem, categories, language)
            except UnrelatedTroubleshootingImage:
                return _inline_notice(_scope_notice(language, image=True))
            except ImageScopeUnavailable:
                return _inline_notice(
                    "I couldn't verify that image right now. Remove it and describe the computer or Wi-Fi problem, or try the image again later."
                )
            analysis_problem = problem
            if image_context:
                analysis_problem = (problem + "\nDetails from attached image: " + image_context)[:MAX_PROBLEM_LENGTH]
                if safety_service.check_request(analysis_problem):
                    return _inline_notice(
                        "The image description may indicate a safety hazard. Stop using the device and contact a qualified technician; alalAI will not guide repair steps for this issue."
                    )
            if device is not None:
                device_snapshot = device.snapshot()
                ai_device = {
                    "type": device_snapshot.get("type") or kind_labels.get(kind, ""),
                    "brand": device_snapshot.get("brand") or (brand_label if (saved_brand or brand) else ""),
                    "model": device_snapshot.get("model") or (
                        model_value if model_value != "Not provided" else ""
                    ),
                }
            elif conversation_mode:
                ai_device = {"type": kind_labels.get(kind, "")}
                if brand_key != brand_service.GENERAL or device_service.clean_brand(brand):
                    ai_device["brand"] = brand_label
                if model_value and model_value != "Not provided":
                    ai_device["model"] = model_value
            else:
                ai_device = {
                    "type": DEVICE_KINDS.get(kind, ""),
                    "brand": brand_label,
                    "model": model_value,
                }
            analysis = ai_service.analyze_problem(
                analysis_problem, categories, fallback=symptom_service.detect_category,
                experience_level=experience_level, language=language,
                device_info=ai_device, prefer_local=True,
            )
            if analysis.get("in_scope") is False:
                return _inline_notice(_scope_notice(language))
            known = knowledge_service.match_error(analysis_problem)  # a curated error beats the AI's guess
            if known and not known.get("generic"):
                analysis["category"], analysis["category_confidence"] = known["category"], None
                analysis["low_confidence"] = False
            elif known and analysis["category"] == "unknown":
                analysis["category"] = known["category"]  # a vague message only fills a gap
            if (not known or known.get("generic")) and symptom_service.is_usb_detection_problem(analysis_problem):
                analysis["category"], analysis["category_confidence"] = "usb", None
                analysis["low_confidence"] = False
            hint = request.form.get("category_hint", "")  # from the screenshot analyzer
            if analysis["category"] == "unknown" and hint in categories:
                analysis["category"] = hint  # only used when nothing else could tell
            if is_router:
                # The router card is explicit: keep the answer in the Wi-Fi/router flow even
                # when the description is vague or the AI guessed another area.
                analysis["category"] = "network"
                analysis["category_confidence"] = None
                analysis["low_confidence"] = False
            category = analysis["category"] if analysis["category"] in tree.START_NODES else "unknown"
            device_route = "networking" if is_router else None
            if category == "audio" and symptom_service.is_microphone_problem(problem):
                device_route = "microphone"
            node = tree.start_for(category, device_route)

        # Do not mutate saved devices or abandon the previous interview until the
        # submitted message and every attached image have passed the scope checks.
        if device is not None and not referral:
            device_service.record_used(device)
        elif (
            conversation_mode and not referral and not is_router
            and current_user.is_authenticated
            and device_service.is_meaningful_selection(kind, saved_brand or brand, saved_model or model)
        ):
            selected_type = device_service.normalize_type(kind)
            saved_device = device_service.auto_save(
                current_user.id,
                device_type=selected_type,
                brand=device_service.clean_brand(saved_brand or brand),
                model=device_service.clean_model(saved_model or model),
                source="conversation",
            )
            if saved_device is not None:
                device = saved_device

        old = session.get("ts")
        if old and old.get("db_id") and store.owned_by(old["db_id"], current_user):
            store.mark_abandoned(old["db_id"])

        if is_router:
            analysis["device_type"], analysis["device"] = "networking", DEVICE_KINDS[kind]
        elif kind in DEVICE_KINDS:
            # The selected PC card is explicit, so it wins over a broad keyword guess.
            analysis["device_type"], analysis["device"] = "computer", DEVICE_KINDS[kind]

        node = tree.resolve_brand_gate(node, brand_key)
        device_info = None if referral else (device.snapshot() if device else None)
        if not referral:
            if not device_info and kind in DEVICE_KINDS:
                device_info = {
                    "name": "",
                    "type": DEVICE_KINDS[kind],
                    "brand": brand_label,
                    "model": model_value,
                    "os": "",
                    "notes": "",
                }
            elif device_info:
                device_info = dict(device_info)
                device_info["brand"] = device_info.get("brand") or brand_label
                device_info["model"] = device_info.get("model") or model_value

        # Every interview belongs to the signed-in workspace account from the start.
        db_id = store.create_session(current_user.id, problem, category, node)
        if db_id and attachment_items:
            attachment_service.save_for_session(db_id, attachment_items)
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
            "start_node": node,
            "revision": 1,
            "experience_level": experience_level,
            "language": language,
            "device_info": device_info,
            "attachments": attachment_service.serialized_for_session(db_id) if db_id else [],
            "brand_key": brand_key,
            "device_scope": brand_service.scope_label(brand_key),
            "history": [],
            "db_id": db_id,
            "feedback_key": secrets.token_urlsafe(24),
            "analysis": {
                k: analysis.get(k)
                for k in (
                    "summary", "symptoms", "possible_causes", "warning", "source", "evidence_sources",
                    "device", "device_type", "device_confidence", "category_confidence", "low_confidence",
                    "scope", "raw",
                )
            },
        }
        return redirect(url_for("troubleshoot.interview"))
    if "ts" in session:
        return redirect(url_for("troubleshoot.interview"))
    return _back_home()


@troubleshoot_bp.route("/attachment/<int:attachment_id>")
@login_required
def attachment(attachment_id):
    """Serve an attached image only to the signed-in owner of its session."""
    item = attachment_service.get_for_session_user(attachment_id, current_user.id)
    if item is None:
        abort(404)
    response = send_file(
        BytesIO(item.data), mimetype=item.mime_type, download_name=item.filename, max_age=0,
    )
    response.headers["Cache-Control"] = "private, no-store"
    return response


@troubleshoot_bp.route("/interview")
@login_required
def interview():
    ts = _get_ts()
    if not ts:
        return _back_home()
    node = _node_or_none(ts)
    if node is None:
        return _stale_session()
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
        sources=reference_service.for_node(node, brand=ts.get("brand_key"), category=ts.get("category")),
        session_references=reference_service.for_session(
            ts, brand=ts.get("brand_key"), category=ts.get("category"), current_node=node,
        ),
        experience_level=ts.get("experience_level", "beginner"),
        conversation_language=ts.get("language", "en"),
        ai_enabled=ai_service.ai_available(),
        feedback_form=FeedbackForm(),
        feedback_saved=_feedback_status(ts.get("feedback_key")),
    )


@troubleshoot_bp.route("/answer", methods=["POST"])
@login_required
def answer():
    ts = _get_ts()
    if not ts:
        return _back_home()
    node = _node_or_none(ts)
    if node is None:
        return _stale_session()
    if not _state_is_current(ts):
        flash("This page is out of date. Use the latest steps on the interview page.", "error")
        return redirect(url_for("troubleshoot.interview"))
    choice = request.form.get("choice", "")
    if _advance_answer(ts, node, choice) is None:
        flash("We couldn't save that answer. Please try again.", "error")
    return redirect(url_for("troubleshoot.interview"))


@troubleshoot_bp.route("/reply", methods=["POST"])
@login_required
def reply():
    ts = _get_ts()
    if not ts:
        return _back_home()
    node = _node_or_none(ts)
    if node is None:
        return _stale_session()
    if node["type"] not in ("question", "step"):
        return redirect(url_for("troubleshoot.interview"))
    if not _state_is_current(ts):
        flash("This page is out of date. Use the latest steps on the interview page.", "error")
        return redirect(url_for("troubleshoot.interview"))
    message = request.form.get("message", "").strip()
    if not message:
        flash("Type a reply or choose one of the answer buttons.", "error")
        return redirect(url_for("troubleshoot.interview"))
    if len(message) > MAX_REPLY_LENGTH:
        flash(f"Please keep your reply to {MAX_REPLY_LENGTH} characters or fewer.", "error")
        return redirect(url_for("troubleshoot.interview"))

    # A reply can reveal a hazard that was not in the original problem description.
    referral = safety_service.check_request(message)
    if referral:
        _refer_mid_session(ts, referral)
        flash("For your safety, we stopped the guided steps and prepared a professional referral.", "ok")
        return redirect(url_for("troubleshoot.interview"))

    written_language = detect_language(message, fallback=ts.get("language", "en"))
    ts["language"] = written_language
    session["ts"] = ts

    choice, issue = conversation_service.interpret_reply(
        message, node, ts["problem"], ts.get("language", "en"), ts.get("history", []),
    )
    if issue:
        ts["reply_draft"] = message
        session["ts"] = ts
        flash({
            "unclear": "I couldn't match that to an answer. Please rephrase it or choose one of the buttons.",
            "ai_error": "I couldn't process that reply right now. Please try again or choose one of the buttons.",
            "out_of_scope": _scope_notice(written_language),
        }.get(issue, "I couldn't match that to an answer. Please choose one of the buttons."), "error")
        return redirect(url_for("troubleshoot.interview"))

    advanced = _advance_answer(ts, node, choice, reply_text=message)
    if advanced is None:
        flash("We couldn't save that answer. Please try again.", "error")
    elif advanced is False:
        flash("I couldn't match that to an answer. Please choose one of the buttons.", "error")
    return redirect(url_for("troubleshoot.interview"))


@troubleshoot_bp.route("/feedback", methods=["POST"])
@login_required
def feedback():
    """Accept an optional review only for this browser's resolved troubleshooting run."""
    ts = _get_ts()
    if not ts:
        return _back_home()
    node = _node_or_none(ts)
    if node is None:
        return _stale_session()
    if node["type"] != "resolved":
        return redirect(url_for("troubleshoot.interview"))
    key = ts.get("feedback_key") or (f"saved-{ts['db_id']}" if ts.get("db_id") else None)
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
        flash("Thanks for your review", "ok")
    except Exception:
        db.session.rollback()
        flash("We could not save your feedback right now. You can continue without it.", "error")
    return redirect(url_for("troubleshoot.interview"))


@troubleshoot_bp.route("/restart", methods=["POST"])  # changes session/DB state, so POST + CSRF only
@login_required
def restart():
    # The interview was already saved when it started. Starting over only clears the
    # in-progress browser state and marks an unfinished saved row as abandoned.
    ts = session.pop("ts", None)
    if ts and ts.get("db_id") and store.owned_by(ts["db_id"], current_user):
        store.mark_abandoned(ts["db_id"])
    return _back_home()


@troubleshoot_bp.route("/teach", methods=["POST"])
@login_required
def teach():
    ts = _get_ts()
    if not ts:
        return _back_home()
    node = _node_or_none(ts)
    if node is None:
        return _stale_session()
    if node["type"] not in ("resolved", "escalate"):
        return redirect(url_for("troubleshoot.interview"))

    default_level = {"non_tech": "non_tech", "beginner": "beginner", "professional": "technical"}.get(
        ts.get("experience_level"), "beginner"
    )
    level = request.form.get("level", default_level)
    if level not in learning.LEVELS:
        level = "beginner"

    made = session.get("lessons_made", 0)  # protects the free AI limit
    device_info = ts.get("device_info") or {}
    lesson, source = learning.get_lesson(
        ts.get("db_id"), level, ts["problem"], ts["history"], node,
        allow_ai=made < learning.MAX_AI_LESSONS_PER_VISIT,
        conversation_language=ts.get("language", "en"),
        category=ts.get("category"),
        brand=ts.get("brand_key"), model=device_info.get("model"),
    )
    if source == "ai":
        session["lessons_made"] = made + 1

    return render_template(
        "learning/teach_me.html",
        ts=ts, lesson=lesson, source=source, level=level,
        category_label=tree.CATEGORY_LABELS.get(ts["category"], ""),
    )
