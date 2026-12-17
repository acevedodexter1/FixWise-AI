"""Regressions for AI outage, JSON parsing and config hygiene found in the Phase 0B audit."""
import io

import pytest

from config import validate_ai_base_url
from services import (
    admin_service, ai_service, conversation_service, learning_service,
    screenshot_service, symptom_service,
)

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 20
CATEGORIES = {"network": "Internet and network", "unknown": "Not sure yet"}


class QuotaError(Exception):
    status_code = 402


class _FakeClient:
    def __init__(self, calls, error=None):
        self.calls = calls
        self.error = error
        self.chat = self

    @property
    def completions(self):
        return self

    def create(self, **kwargs):
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        return type("Response", (), {
            "choices": [type("Choice", (), {
                "message": type("Message", (), {"content": '{"category": "network"}'})()
            })()]
        })()


@pytest.fixture
def ai_ready(client):
    app = client.application
    keys = ("AI_API_KEY", "AI_BASE_URL", "AI_MODEL", "AI_VISION_MODEL")
    original = {key: app.config.get(key) for key in keys}
    with app.app_context():
        ai_service.reset_ai_availability()
    yield app
    app.config.update(original)
    with app.app_context():
        ai_service.reset_ai_availability()


def test_402_falls_back_to_keywords_and_opens_a_cooldown(ai_ready, monkeypatch, caplog):
    app = ai_ready
    app.config["AI_API_KEY"] = "test-key"
    calls = []
    monkeypatch.setattr(ai_service, "_client_for_config", lambda cfg: _FakeClient(calls, QuotaError("billing hard limit reached")))

    with app.app_context():
        first = ai_service.analyze_problem(
            "walay internet sa router ko", CATEGORIES, fallback=symptom_service.detect_category,
        )
        status = ai_service.ai_status()
        second = ai_service.analyze_problem(
            "walay internet sa router ko", CATEGORIES, fallback=symptom_service.detect_category,
        )

    assert first["source"] == "keywords" and first["category"] == "network"
    assert second["source"] == "keywords"
    assert status["configured"] is True and status["available"] is False
    assert len(calls) == 1  # the second request must not hit the unpaid provider again
    assert "AI analysis unavailable" in caplog.text
    assert "Traceback" not in caplog.text


def test_new_key_is_an_explicit_retry(ai_ready):
    app = ai_ready
    app.config["AI_API_KEY"] = "old-key"
    with app.app_context():
        ai_service.mark_unavailable(QuotaError("quota exceeded"))
        assert ai_service.ai_available() is False
        app.config["AI_API_KEY"] = "new-key"
        assert ai_service.ai_available() is True


def test_json_parser_ignores_fences_prose_and_trailing_commas():
    raw = (
        'Here is the result:\n```json\n'
        '{"category": "network", "symptoms": ["a,b"], "possible_causes": ["router",],}\n'
        '```\nHope that helps.'
    )
    parsed = ai_service.parse_json_object(raw)
    assert parsed["category"] == "network"
    assert parsed["symptoms"] == ["a,b"]
    assert parsed["possible_causes"] == ["router"]
    with pytest.raises(ValueError):
        ai_service.parse_json_object("no object here")


@pytest.mark.parametrize("value", [
    "not-a-url",
    "http://api.example.com/v1",
    "https://user:pw@api.example.com/v1",
    "https://api.example.com/v1?key=abc",
])
def test_ai_base_url_rejects_unsafe_config(value):
    with pytest.raises(RuntimeError):
        validate_ai_base_url(value)


def test_ai_base_url_allows_local_test_endpoint_only_with_a_flag():
    validate_ai_base_url("http://localhost:11434/v1")
    validate_ai_base_url("http://api.example.com/v1", env={"AI_ALLOW_INSECURE_BASE_URL": "1"})


def test_screenshot_page_and_upload_show_one_unavailable_state(ai_ready, client, monkeypatch):
    app = ai_ready
    app.config["AI_API_KEY"] = "test-key"
    with app.app_context():
        ai_service.mark_unavailable(QuotaError("quota exceeded"))

    html = client.get("/troubleshoot/screenshot").get_data(as_text=True)
    assert 'type="file"' not in html
    assert "temporarily unavailable" in html

    calls = []
    monkeypatch.setattr(screenshot_service, "read_with_ai", lambda *a, **k: calls.append(a))
    response = client.post(
        "/troubleshoot/screenshot",
        data={"error_text": "", "screenshot": (io.BytesIO(PNG), "shot.png")},
        content_type="multipart/form-data",
    ).get_data(as_text=True)
    assert calls == []
    assert "temporarily unavailable" in response

    typed = client.post(
        "/troubleshoot/screenshot",
        data={"error_text": "USB device not recognized"},
        content_type="multipart/form-data",
    ).get_data(as_text=True)
    assert "USB device not recognized" in typed
    with client.session_transaction() as browser_session:
        assert browser_session.get("shots_made", 0) == 0


def test_typed_screenshot_still_works_when_the_ai_is_off(ai_ready, client):
    html = client.post(
        "/troubleshoot/screenshot",
        data={"error_text": "DNS_PROBE_FINISHED_NO_INTERNET"},
        content_type="multipart/form-data",
    ).get_data(as_text=True)
    assert "Website address could not be found" in html


def test_lesson_uses_the_builtin_explanation_during_a_cooldown(ai_ready, monkeypatch):
    app = ai_ready
    app.config["AI_API_KEY"] = "test-key"
    with app.app_context():
        ai_service.mark_unavailable(QuotaError("payment required"))
    called = []
    monkeypatch.setattr(ai_service, "_call_model", lambda *a, **k: called.append(a))

    node = {"type": "resolved", "cause": "A loose cable", "learn": "Reseat the cable."}
    with app.app_context():
        lesson, source = learning_service.get_lesson(None, "beginner", "wifi is down", [], node)

    assert source == "builtin" and lesson["what_happened"].startswith("A loose cable")
    assert called == []


def test_free_form_reply_still_maps_locally_during_a_cooldown(ai_ready, monkeypatch):
    app = ai_ready
    app.config["AI_API_KEY"] = "test-key"
    with app.app_context():
        ai_service.mark_unavailable(QuotaError("quota exceeded"))
    called = []
    monkeypatch.setattr(ai_service, "_call_model", lambda *a, **k: called.append(a))

    node = {"type": "step", "fixed": "It worked", "not_fixed": "Still not working", "tried": "I already tried this"}
    with app.app_context():
        choice, error = conversation_service.interpret_reply("gumagana na", node, "walang internet")

    assert choice == "fixed" and error is None
    assert called == []


def test_free_form_reply_uses_local_match_before_ai_when_available(ai_ready, monkeypatch):
    app = ai_ready
    app.config["AI_API_KEY"] = "test-key"
    called = []
    monkeypatch.setattr(ai_service, "_call_model", lambda *a, **k: called.append(a))

    node = {"type": "step", "fixed": "It worked", "not_fixed": "Still not working", "tried": "I already tried this"}
    with app.app_context():
        choice, error = conversation_service.interpret_reply("hindi pa gumagana", node, "walang internet")

    assert choice == "not_fixed" and error is None
    assert called == []


def test_admin_settings_report_the_temporary_state(ai_ready):
    app = ai_ready
    app.config["AI_API_KEY"] = "test-key"
    with app.app_context():
        ai_service.mark_unavailable(QuotaError("quota exceeded"))
        settings = admin_service.ai_settings()
    assert settings["enabled"] is True and settings["available"] is False
