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
    return re.findall(r'<button type="button"[^>]*data-text="([^"]+)"', html)


def test_home_has_one_conversation_composer_without_device_cards(client):
    html = _home_html(client)
    assert 'id="chat-welcome"' in html
    assert 'id="chat-welcome-props"' in html
    assert 'name="device_kind"' not in html
    assert 'name="device_brand"' not in html
    assert 'name="device_model"' not in html
    assert 'studio-deck' not in html
    assert 'data-device-fields="computer"' not in html


def test_removed_devices_are_not_offered(client):
    html = _home_html(client)
    assert "Coming soon" not in html
    assert "Mobile phone" not in html and 'value="mobile"' not in html
    assert "My printer will not print." not in html
    assert html.count('type="radio"') == 0


def test_conversation_intake_is_loaded_without_preselection(client):
    with client.session_transaction() as browser_session:
        browser_session["experience_level"] = "beginner"
        browser_session["language"] = "en"
        browser_session["onboarding_complete"] = True
    html = page(client, "/")
    assert 'id="chat-welcome"' in html
    assert 'chat-welcome-props' in html
    assert 'studio-deck' not in html
    assert 'device_kind" value="laptop"' not in html


def test_pc_intake_validates_device_type_and_brand_on_the_server(client):
    missing_type = client.post("/troubleshoot", data={
        "intake_version": "pc-v1", "device_brand": "Acer", "device_model": "Aspire 5",
        "problem": "no sound",
    }, follow_redirects=True)
    assert "Choose Laptop PC, Desktop PC or Router / Wi-Fi" in missing_type.get_data(as_text=True)
    with client.session_transaction() as browser_session:
        assert "ts" not in browser_session

    too_long_brand = client.post("/troubleshoot", data={
        "intake_version": "pc-v1", "device_kind": "laptop", "device_brand": "A" * 61,
        "device_model": "Aspire 5", "problem": "no sound",
    }, follow_redirects=True)
    assert "60 characters or fewer" in too_long_brand.get_data(as_text=True)
    with client.session_transaction() as browser_session:
        assert "ts" not in browser_session


def test_selected_pc_type_and_brand_are_kept_in_the_interview(client):
    client.post("/troubleshoot", data={
        "intake_version": "pc-v1", "device_kind": "laptop", "device_brand": "Acer",
        "device_model": "Aspire 5", "problem": "there is no sound from my speakers",
    })
    with client.session_transaction() as browser_session:
        assert browser_session["ts"]["device_info"]["type"] == "Laptop"
        assert browser_session["ts"]["device_info"]["brand"] == "Acer"
        assert browser_session["ts"]["device_info"]["model"] == "Aspire 5"
        assert browser_session["ts"]["brand_key"] == "acer"
    assert "Laptop · Acer" in page(client)
    assert "Aspire 5" in page(client)


def test_the_page_has_no_mock_conversation_and_exposes_the_learning_guide(client):
    html = page(client, "/")
    assert "Example conversation" not in html
    assert "Learn the basics" not in html
    assert "/learn" in html


def test_learning_page_has_a_real_guided_path_and_working_destinations(client):
    response = client.get("/learn")
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "Start with a real problem" in html
    assert "Follow safe steps" in html
    assert "Review what you learned" in html
    assert 'href="/troubleshoot/screenshot"' in html
    assert 'href="/dashboard/history"' in html


def test_the_page_is_set_up_for_small_screens(client):
    assert 'name="viewport" content="width=device-width, initial-scale=1' in page(client, "/")


def test_old_preferences_no_longer_block_the_conversation_dashboard(client):
    with client.session_transaction() as browser_session:
        browser_session["experience_level"] = "professional"
        browser_session["language"] = "tl"

    html = page(client, "/")
    assert 'id="chat-welcome"' in html
    assert "Choose your guidance level" not in html
    assert "Choose your language" not in html


def test_legacy_onboarding_routes_redirect_to_the_conversation_dashboard(client):
    experience = client.post("/experience", data={"experience_level": "non_tech"})
    assert experience.status_code == 302
    assert experience.headers["Location"].endswith("/")

    response = client.post("/language", data={"language": "ceb"}, follow_redirects=True)
    html = response.get_data(as_text=True)
    assert 'id="chat-welcome"' in html
    assert "Choose your guidance level" not in html
    assert "Choose your language" not in html
    with client.session_transaction() as browser_session:
        assert browser_session["experience_level"] == "non_tech"
        # UI language is fixed to English; legacy language preference must not change app UI.
        assert browser_session.get("language", "en") == "en"
        assert browser_session["onboarding_complete"] is True
        assert "onboarding_level_selected" not in browser_session


@pytest.mark.parametrize("text", [
    "My laptop is very slow and keeps freezing.",
    "There is no sound from my speakers.",
    "My screen is black.",
    "My computer shows a blue screen.",
])
def test_common_free_text_still_reaches_a_real_category_without_the_ai(text):
    assert symptom_service.detect_category(text) != "unknown", text


def test_the_chosen_device_card_is_remembered(client):
    client.post("/troubleshoot", data={
        "problem": "my wifi has no internet", "device_kind": "desktop",
        "device_brand": "general", "device_model": "Test laptop",
    })
    with client.session_transaction() as browser_session:
        analysis = browser_session["ts"]["analysis"]
    assert analysis["device_type"] == "computer" and analysis["device"] == "Desktop PC"


def test_an_unknown_device_card_value_is_ignored(client):
    client.post("/troubleshoot", data={
        "problem": "my wifi has no internet", "device_kind": "toaster",
        "device_brand": "general", "device_model": "Test laptop",
    })
    with client.session_transaction() as browser_session:
        assert browser_session["ts"]["analysis"]["device"] in ("", None)


def test_router_card_uses_the_network_flow_and_keeps_brand_and_model(client):
    client.post("/troubleshoot", data={
        "intake_version": "pc-v1", "device_kind": "router", "device_brand": "general",
        "device_model": "AX1800", "problem": "my internet is slow",
    })
    with client.session_transaction() as browser_session:
        ts = browser_session["ts"]
        assert ts["category"] == "network" and ts["node"] == "n_router_start"
        assert ts["analysis"]["device_type"] == "networking"
        assert ts["analysis"]["device"] == "Router / Wi-Fi"
        assert ts["device_info"]["type"] == "Router / Wi-Fi"
        assert ts["device_info"]["model"] == "AX1800"


def test_conversation_mode_redirects_unsupported_smartphone_and_printer_scope(client):
    for problem in ("My Android phone is overheating", "My printer will not print"):
        response = client.post("/troubleshoot", data={
            "intake_version": "conversation-v1",
            "device_brand": "General",
            "device_model": "Not provided",
            "problem": problem,
        }, follow_redirects=True)
        assert "Smartphone and printer support is limited" in response.get_data(as_text=True)
        with client.session_transaction() as browser_session:
            assert "ts" not in browser_session


def test_router_card_rejects_an_unrelated_description(client):
    response = client.post("/troubleshoot", data={
        "intake_version": "pc-v1", "device_kind": "router", "device_brand": "TP-Link",
        "device_model": "Archer AX1800", "problem": "hhh",
    }, follow_redirects=True)
    assert "Describe the Wi-Fi or router problem first" in response.get_data(as_text=True)
    with client.session_transaction() as browser_session:
        assert "ts" not in browser_session


def test_router_conversation_mode_starts_the_network_flow(client):
    response = client.post("/troubleshoot", data={
        "intake_version": "conversation-v1",
        "device_kind": "router",
        "device_brand": "General",
        "device_model": "Not provided",
        "problem": "My Wi-Fi is connected but the internet is slow",
    })
    assert response.status_code == 302
    with client.session_transaction() as browser_session:
        assert browser_session["ts"]["category"] == "network"
        assert browser_session["ts"]["analysis"]["device"] == "Router / Wi-Fi"


def test_router_flow_has_its_own_start_node(client):
    from services import decision_tree_service as tree
    assert tree.start_for("network", "networking") == "n_router_start"
    assert tree.start_for("network") == "n_start"


def test_router_hazard_is_referred_before_the_vague_problem_check(client):
    client.post("/troubleshoot", data={
        "intake_version": "pc-v1", "device_kind": "router", "device_brand": "TP-Link",
        "device_model": "Archer AX1800", "problem": "may amoy sunog",
    })
    with client.session_transaction() as browser_session:
        assert browser_session["ts"]["node"] == "x_hazard"


def test_a_hazard_is_still_referred_whatever_card_was_chosen(client):
    html = start(client, "my laptop is smoking")  # no card
    assert "Professional assistance" in html
    client.post("/troubleshoot", data={
        "problem": "my laptop is smoking", "device_kind": "laptop",
        "device_brand": "general", "device_model": "Test laptop",
    })
    with client.session_transaction() as browser_session:
        assert browser_session["ts"]["node"] == "x_hazard"


@pytest.mark.parametrize("problem", [
    "Walang koneksyon sa bahay",
    "Dili gyud mo-konek ang wifi",
    "walang net",
])
def test_router_card_accepts_localized_problem_wording(client, problem):
    client.post("/troubleshoot", data={
        "intake_version": "pc-v1", "device_kind": "router",
        "router_brand": "TP-Link", "router_model": "Archer AX1800",
        "problem": problem,
    })
    with client.session_transaction() as browser_session:
        ts = browser_session["ts"]
        assert ts["category"] == "network" and ts["node"] == "n_router_start"
        assert ts["device_info"]["brand"] == "TP-Link"
        assert ts["device_info"]["model"] == "Archer AX1800"


def test_router_intake_is_usable_without_javascript(client):
    # No-JS posts only the router fields: a laptop brand must never be used.
    client.post("/troubleshoot", data={
        "intake_version": "pc-v1", "device_kind": "router",
        "router_brand": "NETGEAR", "router_model": "Orbi RBK20",
        "problem": "my wifi will not connect",
    })
    with client.session_transaction() as browser_session:
        ts = browser_session["ts"]
    assert ts["device_info"]["brand"] == "NETGEAR"
    assert ts["device_info"]["model"] == "Orbi RBK20"
    assert ts["brand_key"] == "netgear"


def test_router_card_ignores_a_laptop_brand_when_router_fields_are_present(client):
    client.post("/troubleshoot", data={
        "intake_version": "pc-v1", "device_kind": "router",
        "router_brand": "D-Link", "router_model": "DIR-825",
        "device_brand": "Acer", "device_model": "Aspire 5",
        "problem": "internet is not working",
    })
    with client.session_transaction() as browser_session:
        assert browser_session["ts"]["device_info"]["brand"] == "D-Link"


def test_conversation_ui_does_not_require_javascript_device_sets(client):
    html = _home_html(client)
    assert 'id="chat-welcome"' in html
    assert 'chat-welcome-props' in html
    assert "data-device-fields" not in html
