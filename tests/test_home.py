"""Home page: device cards, quick problem chips and the device the user chose."""
import re

import pytest

from conftest import page, start
from services import symptom_service


def _home_html(client):
    with client.session_transaction() as browser_session:
        browser_session["experience_level"] = "beginner"
        browser_session["language"] = "en"
        browser_session["onboarding_complete"] = True
    return page(client, "/")


def _chips(html):
    return re.findall(r'<button type="button" data-text="([^"]+)"', html)


def test_home_has_laptop_and_desktop_cards(client):
    html = _home_html(client)
    assert 'name="device_kind" value="laptop"' in html
    assert 'name="device_kind" value="desktop"' in html


def test_devices_without_guided_steps_are_shown_as_coming_soon_and_cannot_be_chosen(client):
    html = _home_html(client)
    assert html.count("Coming soon") == 2
    assert 'value="mobile"' not in html and 'value="router"' not in html
    assert "Mobile phone" in html
    assert html.count('type="radio"') == 2


def test_pc_intake_asks_for_type_and_optional_brand(client):
    with client.session_transaction() as browser_session:
        browser_session["experience_level"] = "beginner"
        browser_session["language"] = "en"
        browser_session["onboarding_complete"] = True
    html = page(client, "/")

    assert 'name="intake_version" value="pc-v1"' in html
    assert 'name="device_kind" value="laptop" required' in html
    assert 'name="device_kind" value="desktop" required' in html
    assert 'name="device_brand"' in html and 'maxlength="60"' in html


def test_pc_intake_validates_device_type_and_brand_on_the_server(client):
    missing_type = client.post("/troubleshoot", data={
        "intake_version": "pc-v1", "device_brand": "Acer", "problem": "no sound",
    }, follow_redirects=True)
    assert "Choose Laptop PC or Desktop PC" in missing_type.get_data(as_text=True)
    with client.session_transaction() as browser_session:
        assert "ts" not in browser_session

    too_long_brand = client.post("/troubleshoot", data={
        "intake_version": "pc-v1", "device_kind": "laptop", "device_brand": "A" * 61,
        "problem": "no sound",
    }, follow_redirects=True)
    assert "60 characters or fewer" in too_long_brand.get_data(as_text=True)
    with client.session_transaction() as browser_session:
        assert "ts" not in browser_session


def test_selected_pc_type_and_brand_are_kept_in_the_interview(client):
    client.post("/troubleshoot", data={
        "intake_version": "pc-v1", "device_kind": "laptop", "device_brand": "Acer",
        "problem": "there is no sound from my speakers",
    })
    with client.session_transaction() as browser_session:
        assert browser_session["ts"]["device_info"]["type"] == "Laptop"
        assert browser_session["ts"]["device_info"]["brand"] == "Acer"
    assert "Laptop · Acer" in page(client)


def test_the_page_has_no_mock_conversation_and_no_empty_learn_page(client):
    html = page(client, "/")
    assert "Example conversation" not in html
    assert "Learn the basics" not in html and "/learn" not in html


def test_the_page_is_set_up_for_small_screens(client):
    assert 'name="viewport" content="width=device-width, initial-scale=1' in page(client, "/")


def test_welcome_page_is_the_first_route_even_when_old_preferences_exist(client):
    with client.session_transaction() as browser_session:
        browser_session["experience_level"] = "professional"
        browser_session["language"] = "tl"

    html = page(client, "/")
    assert "Maligayang pagdating sa alalAI" in html
    assert 'name="experience_level" value="professional" checked' in html
    assert 'name="device_kind" value="laptop"' not in html


def test_home_is_unlocked_only_after_both_onboarding_steps(client):
    first = client.post("/experience", data={"experience_level": "non_tech"})
    assert first.status_code == 302 and "/language" in first.headers["Location"]
    assert "Welcome to alalAI" in client.get("/").get_data(as_text=True)

    response = client.post("/language", data={"language": "ceb"}, follow_redirects=True)
    html = response.get_data(as_text=True)
    assert 'name="device_kind" value="laptop"' in html
    assert "Welcome to alalAI" not in html
    with client.session_transaction() as browser_session:
        assert browser_session["experience_level"] == "non_tech"
        assert browser_session["language"] == "ceb"
        assert browser_session["onboarding_complete"] is True
        assert "onboarding_level_selected" not in browser_session


@pytest.mark.parametrize("text", _chips(open("templates/home.html", encoding="utf-8").read()))
def test_every_quick_problem_reaches_a_real_category_without_the_ai(text):
    assert symptom_service.detect_category(text) != "unknown", text


def test_there_are_quick_problems_to_tap(client):
    assert len(_chips(_home_html(client))) >= 8


def test_the_chosen_device_card_is_remembered(client):
    client.post("/troubleshoot", data={"problem": "my wifi has no internet", "device_kind": "desktop"})
    with client.session_transaction() as browser_session:
        analysis = browser_session["ts"]["analysis"]
    assert analysis["device_type"] == "computer" and analysis["device"] == "Desktop PC"


def test_an_unknown_device_card_value_is_ignored(client):
    client.post("/troubleshoot", data={"problem": "my wifi has no internet", "device_kind": "toaster"})
    with client.session_transaction() as browser_session:
        assert browser_session["ts"]["analysis"]["device"] in ("", None)


def test_the_words_about_a_phone_beat_the_laptop_card(client):
    client.post("/troubleshoot", data={"problem": "my phone has no internet", "device_kind": "laptop"})
    with client.session_transaction() as browser_session:
        assert browser_session["ts"]["analysis"]["device_type"] == "mobile"


def test_a_hazard_is_still_referred_whatever_card_was_chosen(client):
    html = start(client, "my laptop is smoking")  # no card
    assert "Professional assistance" in html
    client.post("/troubleshoot", data={"problem": "my laptop is smoking", "device_kind": "laptop"})
    with client.session_transaction() as browser_session:
        assert browser_session["ts"]["node"] == "x_hazard"
