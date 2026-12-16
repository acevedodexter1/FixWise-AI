"""Regressions for the reported laptop case, editable inputs, voice and language matching."""
import re
from pathlib import Path

from conftest import page, start
from services import i18n_service, retrieval_service, source_service

ROOT = Path(__file__).resolve().parent.parent

REPORTED_TAGLOG = (
    "yung laptop ko biglang namatay at naka on ang power led indicator "
    "pero hindi ko alam kung paano i-diagnose"
)
REPORTED_BISAYA = (
    "akong laptop kalit nga namatay apan naka on ang power light "
    "ug wala koy ideya unsaon pagsusi"
)
REPORTED_ENGLISH = "my laptop suddenly died but the power LED indicator is on"
EXACT_REPORT = (
    "example lang yung loptap ko biglang namatay at naka on ang power led indicator "
    "pero di niya alam kung paano at hindi rin gumagana ang text area at yung throuh "
    "voice help mo to diognose this and reseacher more syntomes common na nagyayari "
    "sa mga devices then i try sa app if ma gets niya at tama ang kanyang suggestion "
    "enclude mo na rin in tagalog or bissya dapat kung anong language ganun din ang response niya"
)


def _current(client):
    with client.session_transaction() as browser_session:
        return browser_session["ts"]["node"]


def _language(client):
    with client.session_transaction() as browser_session:
        # UI language is fixed to English; conversation language is scoped to the session.
        return browser_session.get("language", "en"), browser_session["ts"]["language"]


def _home_html(client):
    with client.session_transaction() as browser_session:
        browser_session["experience_level"] = "beginner"
        browser_session["language"] = "en"
        browser_session["onboarding_complete"] = True
    return page(client, "/")


def test_input_language_is_detected_without_guessing():
    assert i18n_service.detect_language(REPORTED_TAGLOG) == "tl"
    assert i18n_service.detect_language(REPORTED_BISAYA) == "ceb"
    assert i18n_service.detect_language(REPORTED_ENGLISH) == "en"
    assert i18n_service.detect_language("") == "en"


def test_exact_reported_message_is_not_blocked_and_answers_in_tagalog(client):
    html = start(client, EXACT_REPORT)

    assert _language(client)[1] == "tl"
    assert "Pagbukas at asul na iskrin" in html
    with client.session_transaction() as browser_session:
        assert browser_session["ts"]["category"] == "boot"
        assert browser_session["ts"]["node"] == "w_start"


def test_reported_laptop_case_uses_tagalog_and_reaches_the_safe_power_check(client):
    html = start(client, REPORTED_TAGLOG)

    assert _language(client)[1] == "tl"
    assert '<html lang="en">' in html
    assert "Pagbukas at asul na iskrin" in html
    assert "Ano ang nangyayari kapag binuksan mo ang computer?" in html
    assert "Sandaling bumukas ang laptop" in html
    with client.session_transaction() as browser_session:
        assert browser_session["ts"]["category"] == "boot"

    html = client.post("/troubleshoot/answer", data={"choice": "6"}, follow_redirects=True).get_data(as_text=True)
    assert _current(client) == "w_power_reset"
    assert "Suriin ang power nang ligtas" in html
    assert "Iba-iba ang kulay ng ilaw ng power" in html
    assert "Huwag paulit-ulit na subukan ang power" in html
    assert "Troubleshooting blank screens in Windows" in html
    # 'general' never borrows a manufacturer's citation.
    assert "How to Troubleshoot Power Issues on a Dell Laptop" not in html


def test_reported_laptop_case_in_bisaya_and_english_matches_the_written_language(client):
    bisaya = start(client, REPORTED_BISAYA)
    assert _language(client)[1] == "ceb"
    assert '<html lang="en">' in bisaya
    assert "Pagsugod ug asul nga iskrin" in bisaya
    assert "Unsa ang mahitabo kung i-on nimo ang computer?" in bisaya

    with client.session_transaction() as browser_session:
        browser_session.pop("ts")
    english = start(client, REPORTED_ENGLISH)
    assert _language(client)[1] == "en"
    assert '<html lang="en">' in english
    assert "Startup and blue screen" in english
    assert "What happens when you turn the computer on?" in english


def test_dell_selection_adds_only_dell_and_general_citations(client):
    html = start(client, REPORTED_ENGLISH, device_brand="dell", device_model="XPS 13")
    html = client.post("/troubleshoot/answer", data={"choice": "6"}, follow_redirects=True).get_data(as_text=True)

    assert "How to Troubleshoot Power Issues on a Dell Laptop" in html
    assert "Troubleshooting blank screens in Windows" in html
    assert "How to fix HP laptop and computer power on and boot up problems" not in html
    assert "www.dell.com/support/kbdoc/en-us/000124389" in html


def test_hp_selection_adds_only_hp_and_general_citations(client):
    html = start(client, REPORTED_ENGLISH, device_brand="hp", device_model="Pavilion 15")
    html = client.post("/troubleshoot/answer", data={"choice": "6"}, follow_redirects=True).get_data(as_text=True)

    assert "How to fix HP laptop and computer power on and boot up problems" in html
    assert "Troubleshooting blank screens in Windows" in html
    assert "How to Troubleshoot Power Issues on a Dell Laptop" not in html
    assert "support.hp.com/us-en/help/computer/power-boot-issues" in html


def test_power_sources_are_registered_and_brand_scoped():
    assert "ms_blank_screen" in source_service.SOURCES
    assert "dell_power_issues" in source_service.SOURCES
    assert "hp_power_boot" in source_service.SOURCES

    node = {"type": "step", "sources": ["ms_blank_screen", "dell_power_issues", "hp_power_boot"]}
    dell = [item["id"] for item in source_service.for_node(node, brand="dell")]
    hp = [item["id"] for item in source_service.for_node(node, brand="hp")]
    general = [item["id"] for item in source_service.for_node(node, brand="general")]

    assert dell == ["ms_blank_screen", "dell_power_issues"]
    assert hp == ["ms_blank_screen", "hp_power_boot"]
    assert general == ["ms_blank_screen"]


def test_new_power_pages_are_retrievable_only_for_their_brand():
    query = "laptop power LED on but no display after sudden shutdown"
    assert any(doc["id"] == "ms_blank_screen" for doc in retrieval_service.retrieve(query, "boot"))
    assert any(doc["id"] == "dell_power_issues" for doc in retrieval_service.retrieve(query, "boot", brand="dell"))
    assert any(doc["id"] == "hp_power_boot" for doc in retrieval_service.retrieve(query, "boot", brand="hp"))
    assert retrieval_service.sources_for_ids(["dell_power_issues"], brand="hp") == []
    assert retrieval_service.sources_for_ids(["hp_power_boot"], brand="dell") == []


def test_react_welcome_composer_stays_editable_and_has_voice_fallback(client):
    html = _home_html(client)
    component = (ROOT / "frontend" / "main.jsx").read_text(encoding="utf-8")
    tag = re.search(r"<textarea[\s\S]*?id=\"chat-welcome-message\"[\s\S]*?/>", component)
    assert tag, component[:500]
    assert "readOnly" not in tag.group(0)
    assert "disabled" not in tag.group(0)
    assert 'rows="2"' in tag.group(0)
    assert 'id="chat-welcome"' in html
    assert 'id="chat-welcome-props"' in html
    assert "chat-welcome-mic" in component
    assert '"stopRecordingLabel"' in html
    assert "Voice input is not supported by this browser" in html


def test_chat_reply_textarea_stays_editable_and_has_voice_fallback(client):
    html = start(client, REPORTED_ENGLISH)
    tag = re.search(r"<textarea[^>]*id=\"chat-reply-message\"[^>]*>", html)
    assert tag, html[:500]
    assert "readonly" not in tag.group(0)
    assert "disabled" not in tag.group(0)
    assert "data-chat-reply" in html
    assert 'data-speech-language="en-US"' in html
    assert "data-chat-mic" in html
    assert 'id="chat-reply-status" data-chat-status aria-live="polite"' in html
    assert 'data-stop-recording-label="Stop voice input"' in html

    tagalog_html = start(client, REPORTED_TAGLOG)
    assert 'data-speech-language="fil-PH"' in tagalog_html


def test_free_form_reply_works_even_when_the_answer_engine_is_off(client):
    html = start(client, REPORTED_ENGLISH)
    assert 'class="chat-reply-form"' in html
    assert "Type naturally in English, Tagalog or Bisaya" in html
    assert "Free-form answers are unavailable" not in html


def test_voice_scripts_turn_speech_into_text_and_keep_the_typed_fallback():
    home_js = (ROOT / "frontend" / "main.jsx").read_text(encoding="utf-8")
    chat_js = (ROOT / "static" / "js" / "troubleshoot.js").read_text(encoding="utf-8")
    screenshot_js = (ROOT / "static" / "js" / "screenshot.js").read_text(encoding="utf-8")

    assert "SpeechRecognition" in home_js and "setMessage((current) => [current.trim(), transcript]" in home_js
    assert "SpeechRecognition" in chat_js and "message.value = [message.value.trim(), transcript]" in chat_js
    assert "chat-welcome-mic" in home_js and "data-chat-mic" in chat_js
    assert "permissionDeniedMessage" in home_js
    assert "speechDeniedMessage" in chat_js
    assert 'window.matchMedia("(max-width: 760px)")' in chat_js
    # Pasting a screenshot must not swallow a normal text paste into a description box.
    assert "Never steal a text paste" in screenshot_js
