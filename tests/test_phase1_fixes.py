"""Regression tests for the Phase 1 user-facing fixes."""
import re
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

from extensions import db
from models import TroubleshootingSession
from routes.history import sidebar_item
from services import ai_service, conversation_service, report_service, safety_service, symptom_service, time_service

ROOT = Path(__file__).resolve().parent.parent
CATEGORIES = {"network": "Internet and network", "audio": "Sound and audio", "battery": "Battery and charging"}


# ---------- greeting instead of starting a session ----------

def test_greetings_are_detected_but_problem_messages_are_not():
    for text in ("hi", "Hi!", "hello", "hey there", "hi po", "hello ma'am", "kumusta po", "maayong buntag"):
        assert conversation_service.is_greeting_only(text), text
    for text in ("hi, my laptop has no sound", "hello, walay internet", "kumusta, ayaw mag-on ng laptop ko", ""):
        assert not conversation_service.is_greeting_only(text), text


def test_hi_is_answered_with_a_greeting_instead_of_starting_a_session(client):
    response = client.post("/troubleshoot", data={"problem": "hi"}, follow_redirects=True)
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "Hi! Tell me what&#39;s happening with your device" in html or "Hi! Tell me what's happening with your device" in html
    with client.session_transaction() as browser_session:
        assert "ts" not in browser_session
    with client.application.app_context():
        assert TroubleshootingSession.query.count() == 0


def test_background_hi_submit_returns_the_greeting_inline(client):
    response = client.post(
        "/troubleshoot",
        data={"problem": "Hello po!"},
        headers={"X-Requested-With": "XMLHttpRequest"},
    )
    body = response.get_json()
    assert response.status_code == 200
    assert (
        body["greeting"].startswith("Hi! Tell me what's happening with your device")
        or body["greeting"].startswith("Kumusta!")
    )
    assert any(phrase in body["greeting"] for phrase in (
        "Tell me what's happening", "Ano ang nangyayari", "Unsa ang problema",
    ))
    assert body["redirect"] == "/"
    with client.session_transaction() as browser_session:
        assert "ts" not in browser_session and "_flashes" not in browser_session
    with client.application.app_context():
        assert TroubleshootingSession.query.count() == 0


def test_welcome_composer_shows_the_inline_greeting():
    source = (ROOT / "frontend" / "main.jsx").read_text(encoding="utf-8")
    assert "payload.greeting" in source and "setNotice(payload.greeting)" in source


def test_a_greeting_plus_a_real_issue_still_starts_troubleshooting(client):
    client.post("/troubleshoot", data={
        "problem": "hi, ayaw mag-on ng laptop ko",
        "intake_version": "conversation-v1",
        "device_kind": "laptop",
        "device_brand": "general",
        "device_model": "Test laptop",
    })
    with client.session_transaction() as browser_session:
        assert browser_session["ts"]["problem"] == "hi, ayaw mag-on ng laptop ko"
    with client.application.app_context():
        assert TroubleshootingSession.query.count() == 1


def test_off_topic_recipe_gets_an_inline_scope_notice_without_starting_a_session(client):
    response = client.post(
        "/troubleshoot",
        data={
            "problem": "What are the ingredients of adobo?",
            "intake_version": "conversation-v1",
            "device_kind": "laptop",
            "device_brand": "General",
            "device_model": "Not provided",
        },
        headers={"X-Requested-With": "XMLHttpRequest"},
    )
    assert response.status_code == 200
    assert "not unrelated topics like recipes" in response.get_json()["notice"]
    with client.session_transaction() as browser_session:
        assert "ts" not in browser_session
    with client.application.app_context():
        assert TroubleshootingSession.query.count() == 0


def test_recipe_detection_does_not_block_known_device_symptoms():
    assert conversation_service.is_obviously_off_topic("What are the ingredients of adobo?")
    assert not conversation_service.is_obviously_off_topic("My laptop recipe app will not open")


def test_ai_scope_classification_rejects_an_ambiguous_off_topic_request(client, monkeypatch):
    monkeypatch.setattr("routes.troubleshoot.ai_service.analyze_problem", lambda *a, **k: {
        "in_scope": False,
    })
    response = client.post(
        "/troubleshoot",
        data={
            "problem": "Can you answer a general question?",
            "intake_version": "conversation-v1",
            "device_kind": "laptop",
            "device_brand": "Acer",
            "device_model": "Test device",
        },
        headers={"X-Requested-With": "XMLHttpRequest"},
    )
    assert response.status_code == 200
    assert "not unrelated topics like recipes" in response.get_json()["notice"]
    with client.application.app_context():
        assert TroubleshootingSession.query.count() == 0


def test_scope_notice_is_handled_inline_by_the_welcome_composer():
    source = (ROOT / "frontend" / "main.jsx").read_text(encoding="utf-8")
    assert 'typeof payload.notice === "string"' in source


# ---------- false "No issue described" summary ----------

def test_no_issue_summary_is_dropped_while_real_summaries_remain():
    for summary in (
        "No issue described",
        "No issue was described.",
        "There is no clear problem reported.",
        "The user did not describe any issue.",
        "Nothing was described.",
    ):
        clean = safety_service.validate_analysis(
            {"category": "network", "problem_summary": summary}, CATEGORIES,
        )
        assert clean["summary"] == "", summary
    kept = safety_service.validate_analysis(
        {"category": "network", "problem_summary": "No internet connection on Wi-Fi."}, CATEGORIES,
    )
    assert kept["summary"] == "No internet connection on Wi-Fi."
    assert report_service._clean_analysis({"summary": "No issue described"}) is None


def test_ai_analysis_does_not_keep_a_false_no_issue_summary(monkeypatch):
    monkeypatch.setattr(ai_service, "ai_available", lambda: True)
    monkeypatch.setattr(
        ai_service,
        "_call_model",
        lambda *args, **kwargs: '{"category": "network", "problem_summary": "No issue described"}',
    )
    analysis = ai_service.analyze_problem(
        "my wifi keeps disconnecting", CATEGORIES, symptom_service.detect_category,
    )
    assert analysis["category"] == "network"
    assert analysis["summary"] == ""


# ---------- local time for history ----------

def test_timestamps_render_in_local_time(monkeypatch, client):
    monkeypatch.setitem(client.application.config, "APP_TIMEZONE", "Asia/Manila")
    utc_moment = datetime(2026, 1, 1, 0, 30, tzinfo=timezone.utc)
    assert time_service.format_datetime(utc_moment) == "Jan 01, 2026, 08:30 AM"
    assert time_service.isoformat_local(utc_moment) == "2026-01-01T08:30:00+08:00"

    row = SimpleNamespace(
        id=7, title=None, problem_description="wifi is down", category="network",
        status="ACTIVE", pinned=False, created_at=utc_moment,
    )
    with client.application.test_request_context("/dashboard/history"):
        item = sidebar_item(row)
        assert item["date"] == "Jan 01"
        assert item["createdAt"] == "2026-01-01T08:30:00+08:00"
        rendered = client.application.jinja_env.filters["local_datetime"](utc_moment)
        assert rendered == "Jan 01, 2026, 08:30 AM"


# ---------- upload / AI request timeout ----------

def test_image_uploads_and_ai_starts_get_a_longer_browser_timeout():
    api_js = (ROOT / "frontend" / "api.js").read_text(encoding="utf-8")
    default_timeout = int(re.search(r"API_TIMEOUT_MS = (\d+)", api_js).group(1))
    upload_timeout = int(re.search(r"UPLOAD_TIMEOUT_MS = (\d+)", api_js).group(1))
    start_timeout = int(re.search(r"TROUBLESHOOT_TIMEOUT_MS = (\d+)", api_js).group(1))
    assert default_timeout == 30000
    assert upload_timeout >= 120000 and start_timeout > default_timeout
    assert "timeoutMs: UPLOAD_TIMEOUT_MS" in api_js
    assert "timeoutMs: TROUBLESHOOT_TIMEOUT_MS" in api_js


# ---------- mobile layout keeps reply form and choices reachable ----------

def test_mobile_interview_dock_is_not_height_capped_or_an_inner_scroll_area():
    css = (ROOT / "static" / "css" / "interview-layout.css").read_text(encoding="utf-8")
    mobile = css.split("@media (max-width: 760px)", 1)[1].split("@media (max-width: 420px)", 1)[0]
    assert "height: auto" in mobile and "overflow: visible" in mobile
    dock_rule = mobile.split(".chat-dock {", 1)[1].split("}", 1)[0]
    assert "max-height: none" in dock_rule
    assert "overflow: visible" in dock_rule
    assert "44dvh" not in dock_rule


def test_short_landscape_interview_uses_page_scrolling_instead_of_nested_panels():
    css = (ROOT / "static" / "css" / "interview-layout.css").read_text(encoding="utf-8")
    landscape = css.split(
        "@media (max-width: 1120px) and (max-height: 600px) and (orientation: landscape)",
        1,
    )[1]
    assert "overflow-y: auto" in landscape
    assert "height: auto;" in landscape and "overflow: visible;" in landscape
    assert ".studio-chat .chat-thread" in landscape
    assert ".studio-chat .chat-dock" in landscape


def test_admin_knowledge_tables_and_json_editor_have_mobile_sizing():
    admin_css = (ROOT / "static" / "css" / "admin.css").read_text(encoding="utf-8")
    categories = (ROOT / "templates" / "admin" / "categories.html").read_text(encoding="utf-8")
    error_cases = (ROOT / "templates" / "admin" / "error_cases.html").read_text(encoding="utf-8")
    assert "class=\"admin-table knowledge-table\"" in categories
    assert "class=\"admin-table error-cases-table\"" in error_cases
    assert ".admin-table.knowledge-table tbody tr" in admin_css
    assert ".admin-table.error-cases-table tbody tr" in admin_css
    assert ".page-admin .admin-table.knowledge-table { table-layout: fixed; }" in admin_css
    assert ".file-editor textarea.json-editor { height: 60vh;" in admin_css
