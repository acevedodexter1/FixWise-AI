"""Guest access is fully removed: only signed-in workspace accounts can use the tools."""
import re

import pytest

from conftest import start


PUBLIC_PAGES = ("/login", "/register", "/", "/privacy")
PROTECTED_GET = (
    "/learn",
    "/troubleshoot/interview",
    "/troubleshoot/screenshot",
    "/troubleshoot/report",
    "/troubleshoot/report.pdf",
    "/dashboard/history",
    "/dashboard/session/1/conversation",
    "/dashboard/devices",
    "/dashboard/devices/add",
    "/admin",
)
PROTECTED_POST = (
    "/troubleshoot",
    "/troubleshoot/answer",
    "/troubleshoot/reply",
    "/troubleshoot/feedback",
    "/troubleshoot/restart",
    "/troubleshoot/teach",
)


@pytest.mark.parametrize("url", PUBLIC_PAGES)
def test_sign_in_pages_are_reachable_without_an_account(anonymous_client, url):
    assert anonymous_client.get(url).status_code == 200


def test_home_shows_the_workspace_gate_to_anonymous_visitors(anonymous_client):
    html = anonymous_client.get("/").get_data(as_text=True)
    assert "Sign in to start troubleshooting" in html
    assert "Create account" in html
    assert 'name="device_kind"' not in html


def test_guest_safety_notice_stays_with_the_sign_in_panel(anonymous_client):
    html = anonymous_client.get("/").get_data(as_text=True)
    assert re.search(
        r'<div class="guest-panel-wrap">.*?<p class="start-note studio-note guest-safety-note">.*?</p>\s*</div>\s*</div>',
        html,
        re.S,
    )


@pytest.mark.parametrize("url", PROTECTED_GET)
def test_get_routes_require_login(anonymous_client, url):
    response = anonymous_client.get(url)
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


@pytest.mark.parametrize("url", PROTECTED_POST)
def test_state_changing_routes_require_login(anonymous_client, url):
    response = anonymous_client.post(url, data={"choice": "0", "problem": "walang net"})
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_a_signed_in_workspace_account_can_use_the_tools(client):
    assert client.get("/learn").status_code == 200
    assert client.get("/troubleshoot/screenshot").status_code == 200
    assert client.get("/dashboard/history").status_code == 200
    assert client.get("/dashboard/devices").status_code == 200


def test_sidebar_shows_the_current_thread_and_saved_chats(client):
    start(client, "laptop will not charge")
    html = client.get("/").get_data(as_text=True)
    assert "Conversations" in html
    assert "Saved chats" in html
    assert "laptop will not charge" in html
    assert "View all history" not in html
    assert "/conversation" in html


def test_recent_chat_opens_as_a_saved_conversation(client):
    start(client, "laptop will not charge")
    with client.session_transaction() as browser_session:
        session_id = browser_session["ts"]["db_id"]

    response = client.get(f"/dashboard/session/{session_id}/conversation")
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "Saved conversation" in html
    assert "laptop will not charge" in html
    assert "Continue" in html


def test_duplicate_desktop_nav_links_stay_hidden_and_devices_are_in_the_app_shell(client):
    html = client.get("/").get_data(as_text=True)
    # User navigation: Home, My devices, Learn (Check an error was removed from the sidebar).
    assert html.count('class="nav-desktop-hidden"') == 3
    assert '"devices": "/dashboard/devices"' in html
    assert '"devices": "My devices"' in html
    assert ">Devices<" not in html
    # Admin controls are not part of a normal user's navigation.
    assert ">Admin overview<" not in html
    assert '"admin": false' in html
