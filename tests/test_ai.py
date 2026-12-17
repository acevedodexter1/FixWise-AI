"""Understanding the problem: device normalization, confidence, and the AI-off fallback."""
import json

import pytest

from conftest import start
from services import ai_service, decision_tree_service as tree, safety_service, symptom_service

CATEGORIES = {"battery": "Battery and charging", "network": "Internet and network", "unknown": "Not sure yet"}


# --- normalization ----------------------------------------------------------------------------

@pytest.mark.parametrize("text, expected", [
    ("router won't connect my laptop", "networking"),  # the first device named wins
    ("my modem has no internet", "networking"),
    ("my iPad screen is black", "tablet"),
    ("laptop ko ay mabagal", "computer"),
    ("the pc is slow", "computer"),
    ("Arduino sensor reading is wrong", "electronics"),
    ("my headphone is broken", "unknown"),
    ("dili mo-charge akong selpon", "unknown"),  # phone troubleshooting is no longer offered
    ("something is wrong", "unknown"),
])
def test_detect_device(text, expected):
    assert symptom_service.detect_device(text) == expected


@pytest.mark.parametrize("value, expected", [
    ("Router / Wi-Fi", "networking"),
    ("mobile_device", "unknown"),
    ("computer", "computer"),
    ("Windows PC", "computer"),
    ("toaster", "unknown"),
    (None, "unknown"),
    (42, "unknown"),
])
def test_normalize_device(value, expected):
    assert symptom_service.normalize_device(value) == expected


@pytest.mark.parametrize("value, expected", [
    (0.91, 0.91), ("0.91", 0.91), (91, 0.91), ("91%", 0.91), ("0.5", 0.5), (0, 0.0), (1, 1.0),
    ("high", None), (None, None), (True, None), (-1, None), (150, None),
])
def test_clean_confidence(value, expected):
    assert symptom_service.clean_confidence(value) == expected


@pytest.mark.parametrize("text, expected", [
    ("walang tunog ang laptop ko", "audio"),
    ("mabagal ang laptop ko", "performance"),
    ("lowbat agad ang baterya", "battery"),
    ("walay internet akong cp", "network"),
    ("kulang sa space ang computer", "storage"),
    ("hello po", "unknown"),
])
def test_local_words_work_without_the_ai(text, expected):
    assert symptom_service.detect_category(text) == expected


@pytest.mark.parametrize("text", [
    "akong laptop bigla nalang siya namatay habang ginagamit ko, power led incator nag yellow tapos orange at no display",
    "laptop ko bigla nlng namtay habang ginagamit, power led indcator nag yellow tapos orange at blank screen",
])
def test_taglish_power_shutdown_with_common_typos_routes_to_boot(text):
    assert symptom_service.detect_category(text) == "boot"


def test_power_light_and_black_screen_without_shutdown_stays_display():
    assert symptom_service.detect_category("laptop power LED is on but the screen is black") == "display"


# --- validation and confidence ----------------------------------------------------------------

def test_validate_analysis_adds_standard_device_and_confidence():
    clean = safety_service.validate_analysis({
        "category": "battery", "problem_summary": "Laptop will not charge",
        "device": "Laptop PC", "device_type": "computer",
        "device_confidence": "94%", "category_confidence": 0.89,
    }, CATEGORIES)
    assert clean["device_type"] == "computer"
    assert clean["device_confidence"] == 0.94 and clean["category_confidence"] == 0.89
    assert clean["low_confidence"] is False


def test_validate_analysis_without_the_new_fields_still_works():
    clean = safety_service.validate_analysis({"category": "network"}, CATEGORIES)
    assert clean["device_type"] == "unknown"
    assert clean["device_confidence"] is None and clean["category_confidence"] is None


def test_low_confidence_asks_instead_of_guessing():
    analysis = safety_service.validate_analysis({"category": "battery", "category_confidence": 0.41}, CATEGORIES)
    analysis = safety_service.apply_confidence(analysis)
    assert analysis["category"] == "unknown" and analysis["low_confidence"] is True


def test_missing_or_high_confidence_keeps_the_category():
    for confidence in (None, 0.5, 0.9):
        analysis = safety_service.validate_analysis(
            {"category": "battery", "category_confidence": confidence}, CATEGORIES)
        assert safety_service.apply_confidence(analysis)["category"] == "battery"


# --- analyze_problem with the AI switched on --------------------------------------------------

@pytest.fixture
def ai_on(client, monkeypatch):
    monkeypatch.setitem(client.application.config, "AI_API_KEY", "test-key")
    return client.application


def _fake_reply(monkeypatch, payload):
    monkeypatch.setattr(ai_service, "_call_model", lambda *a, **k: json.dumps(payload))


def test_analyze_problem_returns_device_and_confidence(ai_on, monkeypatch):
    _fake_reply(monkeypatch, {
        "device": "Laptop PC", "device_type": "computer", "device_confidence": 0.94,
        "category": "battery", "category_confidence": 0.89, "problem_summary": "Laptop is not charging",
        "symptoms": ["charging stops"], "possible_causes": ["cable"], "priority": "Low",
    })
    with ai_on.app_context():
        result = ai_service.analyze_problem("dili mo-charge akong laptop", CATEGORIES, fallback=lambda p: "unknown")
    assert result["source"] == "ai" and result["category"] == "battery"
    assert result["device_type"] == "computer" and result["device_confidence"] == 0.94


def test_analyze_problem_low_confidence_becomes_unknown(ai_on, monkeypatch):
    _fake_reply(monkeypatch, {"category": "network", "category_confidence": 0.3, "problem_summary": "Unclear"})
    with ai_on.app_context():
        result = ai_service.analyze_problem("hindi gumagana", CATEGORIES, fallback=lambda p: "unknown")
    assert result["category"] == "unknown" and result["low_confidence"] is True


def test_analyze_problem_fills_in_the_device_from_the_words(ai_on, monkeypatch):
    _fake_reply(monkeypatch, {"category": "battery", "category_confidence": 0.9, "device_type": "unknown"})
    with ai_on.app_context():
        result = ai_service.analyze_problem("mabilis maubos ang baterya ng laptop ko", CATEGORIES,
                                            fallback=lambda p: "unknown")
    assert result["device_type"] == "computer"


def test_analyze_problem_falls_back_to_keywords_when_the_ai_fails(ai_on, monkeypatch):
    def boom(*args, **kwargs):
        raise RuntimeError("provider down")
    monkeypatch.setattr(ai_service, "_call_model", boom)
    with ai_on.app_context():
        result = ai_service.analyze_problem("walay internet sa router ko", CATEGORIES,
                                            fallback=symptom_service.detect_category)
    assert result["source"] == "keywords" and result["category"] == "network"
    assert result["device_type"] == "networking"


def test_the_prompt_lists_the_device_types_and_asks_for_confidence():
    prompt = ai_service._build_prompt(CATEGORIES)
    assert '"networking"' in prompt and '"computer"' in prompt
    assert "category_confidence" in prompt and "device_confidence" in prompt


def test_local_language_prompt_allows_natural_code_switching():
    from services.i18n_service import language_response_rule

    rule = language_response_rule("ceb")
    assert "primarily in natural Cebuano (Bisaya)" in rule
    assert "Follow the user's natural level of code-switching" in rule


def test_classification_prompt_automatically_lists_new_tree_categories():
    categories = {key: label for key, label in tree.CATEGORY_LABELS.items() if key != "unknown"}
    prompt = ai_service._build_prompt(categories)
    assert '"overheating": Overheating & fan noise' in prompt
    assert '"malware_popups": Scam pop-ups & malware' in prompt


@pytest.mark.parametrize("model_category, confidence", [
    ("performance", 0.95),  # broad model label with a heat-related summary
    ("performance", 0.2),   # low confidence must not erase the clear user keyword
    ("unknown", None),
])
def test_original_overheating_input_routes_to_overheating_in_ai_mode(
        client, monkeypatch, model_category, confidence):
    monkeypatch.setitem(client.application.config, "AI_API_KEY", "mock-key")
    monkeypatch.setattr(ai_service, "_call_model", lambda *args, **kwargs: json.dumps({
        "category": model_category,
        "category_confidence": confidence,
        "problem_summary": "The laptop gets hot and the fan is loud.",
    }))

    start(client, "Mabilis na uminit yung laptop ko")

    with client.session_transaction() as browser_session:
        assert browser_session["ts"]["category"] == "overheating"


def test_taglish_power_shutdown_overrides_ai_display_guess(client, monkeypatch):
    monkeypatch.setitem(client.application.config, "AI_API_KEY", "mock-key")
    monkeypatch.setattr(ai_service, "_call_model", lambda *args, **kwargs: json.dumps({
        "category": "display",
        "category_confidence": 0.95,
        "problem_summary": "The screen is blank.",
    }))

    start(client, "akong laptop bigla nalang siya namatay habang ginagamit ko, power led incator nag yellow tapos orange at no display")

    with client.session_transaction() as browser_session:
        assert browser_session["ts"]["category"] == "boot"


def test_clear_user_symptom_overrides_conflicting_ai_category(client, monkeypatch):
    monkeypatch.setitem(client.application.config, "AI_API_KEY", "mock-key")
    monkeypatch.setattr(ai_service, "_call_model", lambda *args, **kwargs: json.dumps({
        "category": "performance",
        "category_confidence": 0.99,
        "problem_summary": "The computer is slow.",
    }))

    start(client, "My computer suddenly has no sound.")

    with client.session_transaction() as browser_session:
        assert browser_session["ts"]["category"] == "audio"
        assert browser_session["ts"]["node"] == "a_start"


# --- end to end, AI off -----------------------------------------------------------------------

def test_taglish_problem_without_ai_reaches_the_right_area(client):
    html = start(client, "walang tunog ang laptop ko")
    assert "<h1>Tunog</h1>" in html
    with client.session_transaction() as browser_session:
        analysis = browser_session["ts"]["analysis"]
    assert analysis["device_type"] == "computer" and analysis["source"] == "keywords"


def test_router_problem_is_recognised_as_a_network_device_without_ai(client):
    start(client, "my router has no internet")
    with client.session_transaction() as browser_session:
        assert browser_session["ts"]["analysis"]["device_type"] == "networking"
        assert browser_session["ts"]["category"] == "network"


def test_device_and_confidence_are_shown_when_the_ai_understood(client, monkeypatch):
    monkeypatch.setitem(client.application.config, "AI_API_KEY", "test-key")
    monkeypatch.setattr(ai_service, "_call_model", lambda *a, **k: json.dumps({
        "device": "Laptop PC", "device_type": "computer", "device_confidence": 0.94,
        "category": "battery", "category_confidence": 0.89, "problem_summary": "The laptop is not charging",
    }))
    html = start(client, "my laptop is acting strangely")
    assert "Device:" in html and "Laptop PC" in html and "94% sure" in html


def test_clear_local_category_skips_the_slow_ai_call(client, monkeypatch):
    monkeypatch.setitem(client.application.config, "AI_API_KEY", "test-key")

    def must_not_run(*args, **kwargs):
        raise AssertionError("clear locally classified problems should not wait for AI")

    monkeypatch.setattr(ai_service, "_call_model", must_not_run)
    start(client, "walang tunog ang laptop ko")
    with client.session_transaction() as browser_session:
        analysis = browser_session["ts"]["analysis"]
        assert browser_session["ts"]["category"] == "audio"
        assert analysis["source"] == "keywords"


def test_ambiguous_problem_still_uses_ai_when_configured(client, monkeypatch):
    monkeypatch.setitem(client.application.config, "AI_API_KEY", "test-key")
    calls = []

    def classify(*args, **kwargs):
        calls.append(True)
        return json.dumps({
            "category": "network", "category_confidence": 0.9,
            "problem_summary": "The network connection is not working.",
        })

    monkeypatch.setattr(ai_service, "_call_model", classify)
    start(client, "something is wrong but I cannot tell what")
    with client.session_transaction() as browser_session:
        assert calls == [True]
        assert browser_session["ts"]["category"] == "network"


def test_low_confidence_shows_the_note_and_the_pick_question(client, monkeypatch):
    monkeypatch.setitem(client.application.config, "AI_API_KEY", "test-key")
    monkeypatch.setattr(ai_service, "_call_model", lambda *a, **k: json.dumps({
        "category": "network", "category_confidence": 0.3, "problem_summary": "The problem is unclear",
    }))
    html = start(client, "hindi gumagana")
    text = html.replace("&#39;", "'")
    assert "I am not sure enough which area this belongs to, so I will ask instead of guessing." in text
    assert "Hindi pa ko sigurado kung anong bahagi ito. Alin ang pinakamalapit sa problema mo?" in text


def test_unknown_problem_still_asks_which_area(client):
    html = start(client, "hindi gumagana")
    assert ("pinakamalapit" in html or "hindi pa ko sigurado" in html.lower()
            or "which sounds closest" in html.lower() or "not sure yet" in html.lower())


# --- the user's own words beat the AI about the device ----------------------------------------

def test_detect_devices_lists_every_device_in_order():
    assert symptom_service.detect_devices("my laptop cannot reach the router") == ["computer", "networking"]
    assert symptom_service.detect_devices("hello") == []


def test_device_hint_only_when_exactly_one_kind_is_named():
    assert symptom_service.device_hint("yung laptop ko ay mainit") == "computer"
    assert symptom_service.device_hint("my laptop cannot reach the router") is None
    assert symptom_service.device_hint("hindi gumagana") is None


@pytest.mark.parametrize("ai_type, text, expected", [
    ("computer", "yung router ko 5 mins lang gagamitin sobrang init", ("networking", True)),
    ("networking", "yung router ko ay mainit", ("networking", False)),
    ("computer", "my laptop cannot reach the router", ("computer", False)),  # two devices: trust the AI
    ("unknown", "my laptop cannot reach the router", ("computer", False)),  # AI had no idea: first named
    ("computer", "hindi gumagana", ("computer", False)),  # no device words: trust the AI
    ("unknown", "hindi gumagana", ("unknown", False)),
])
def test_reconcile_device(ai_type, text, expected):
    assert symptom_service.reconcile_device(ai_type, text) == expected


def test_router_words_beat_an_ai_guess_of_computer(ai_on, monkeypatch):
    _fake_reply(monkeypatch, {
        "device": "computer", "device_type": "computer", "device_confidence": 0.8,
        "category": "performance", "category_confidence": 0.8, "problem_summary": "The device gets very hot",
    })
    with ai_on.app_context():
        result = ai_service.analyze_problem("yung router ko 5 mins lang gagamitin sobrang initna", CATEGORIES,
                                            fallback=lambda p: "unknown")
    assert result["device_type"] == "networking"
    assert result["device"] == "Router / network device" and result["device_confidence"] is None


def test_the_ai_is_told_which_device_the_words_point_to(ai_on, monkeypatch):
    seen = []

    def capture(system_prompt, user_text, **kwargs):
        seen.append(system_prompt)
        return json.dumps({"category": "battery", "category_confidence": 0.9})
    monkeypatch.setattr(ai_service, "_call_model", capture)
    with ai_on.app_context():
        ai_service.analyze_problem("yung router ko ay mainit", CATEGORIES, fallback=lambda p: "unknown")
        ai_service.analyze_problem("hindi gumagana", CATEGORIES, fallback=lambda p: "unknown")
    assert 'point to the device type "networking"' in seen[0]
    assert "Keyword check" not in seen[1]

