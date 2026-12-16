"""Approved-domain sign-up, Google OAuth callback and the temporary password fallback."""
import pytest
from urllib.parse import parse_qs, urlparse

from extensions import db
from models import User
from services import google_auth_service as google


@pytest.fixture
def oauth(anonymous_client):
    client = anonymous_client
    app = client.application
    original = {
        key: app.config.get(key)
        for key in ("GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET", "WORKSPACE_DOMAINS", "LOCAL_LOGIN_ENABLED", "PUBLIC_BASE_URL")
    }
    app.config.update(
        GOOGLE_CLIENT_ID="client-id.apps.googleusercontent.com",
        GOOGLE_CLIENT_SECRET="secret",
        WORKSPACE_DOMAINS=("nemsu.edu.ph",),
        LOCAL_LOGIN_ENABLED=True,
        PUBLIC_BASE_URL="",
    )
    yield client
    app.config.update(original)


def _users():
    return [(user.email, user.role) for user in User.query.order_by(User.id).all()]


def test_registration_accepts_organization_and_gmail_accounts(oauth):
    gmail_client = oauth.application.test_client()
    response = gmail_client.post("/register", data={
        "name": "Student", "email": "student@example.org",
        "password": "password123", "confirm": "password123", "privacy": "y",
    }, follow_redirects=True).get_data(as_text=True)
    assert "Use an approved email account" in response
    with oauth.application.app_context():
        assert _users() == []

    response = oauth.post("/register", data={
        "name": "Student", "email": "student@nemsu.edu.ph",
        "password": "password123", "confirm": "password123", "privacy": "y",
    }, follow_redirects=True).get_data(as_text=True)
    assert "Welcome, Student!" in response
    with oauth.application.app_context():
        assert _users() == [("student@nemsu.edu.ph", "USER")]

    gmail_client = oauth.application.test_client()
    response = gmail_client.post("/register", data={
        "name": "Gmail User", "email": "person@gmail.com",
        "password": "password123", "confirm": "password123", "privacy": "y",
    }, follow_redirects=True).get_data(as_text=True)
    assert "Welcome, Gmail User!" in response
    with oauth.application.app_context():
        assert _users()[-1] == ("person@gmail.com", "USER")


def test_registration_requires_privacy_consent(oauth):
    html = oauth.post("/register", data={
        "name": "No Consent", "email": "noconsent@nemsu.edu.ph",
        "password": "password123", "confirm": "password123",
    }, follow_redirects=True).get_data(as_text=True)
    assert "Please accept the Privacy Notice" in html
    with oauth.application.app_context():
        assert _users() == []


def test_register_page_links_the_privacy_notice(oauth):
    html = oauth.get("/register").get_data(as_text=True)
    assert 'name="privacy"' in html
    assert 'href="/privacy"' in html
    assert "Privacy Notice" in html

    notice = oauth.get("/privacy").get_data(as_text=True)
    assert "Privacy Notice" in notice
    assert "Do not type passwords" in notice


def test_unapproved_domain_account_cannot_use_password_login(oauth):
    with oauth.application.app_context():
        user = User(name="Old", email="old@example.org")
        user.set_password("password123")
        db.session.add(user)
        db.session.commit()
    html = oauth.post("/login", data={
        "email": "old@example.org", "password": "password123",
    }, follow_redirects=True).get_data(as_text=True)
    assert "cannot sign in" in html
    with oauth.session_transaction() as browser_session:
        assert "_user_id" not in browser_session


def test_google_login_starts_an_unrestricted_account_selection_round_trip(oauth):
    response = oauth.get("/auth/google?next=/dashboard/history")
    assert response.status_code == 302
    target = urlparse(response.headers["Location"])
    query = parse_qs(target.query)
    assert target.netloc == "accounts.google.com"
    assert "hd" not in query
    assert query["state"]
    with oauth.session_transaction() as browser_session:
        state = browser_session["google_oauth_state"]
        assert browser_session["google_oauth_next"] == "/dashboard/history"
    assert state == query["state"][0]


def test_google_login_uses_public_callback_and_canonical_host(oauth):
    oauth.application.config["PUBLIC_BASE_URL"] = "https://fixwise.example"
    response = oauth.get("/auth/google")
    assert response.status_code == 302
    assert response.headers["Location"] == "https://fixwise.example/auth/google?next=/"

    response = oauth.get("/auth/google", base_url="https://fixwise.example")
    target = urlparse(response.headers["Location"])
    query = parse_qs(target.query)
    assert target.netloc == "accounts.google.com"
    assert query["redirect_uri"] == ["https://fixwise.example/auth/google/callback"]


def test_register_page_offers_google_below_the_password_form(oauth):
    html = oauth.get("/register").get_data(as_text=True)
    assert 'class="btn btn-google"' in html
    assert html.index('type="submit"') < html.index("Continue with Google")
    assert "@nemsu.edu.ph workspace" not in html


def test_google_callback_rejects_a_mismatched_state(oauth, monkeypatch):
    called = []
    monkeypatch.setattr(google, "profile_from_code", lambda *a, **k: called.append(a))
    oauth.get("/auth/google")
    response = oauth.get("/auth/google/callback?code=abc&state=wrong", follow_redirects=True)
    assert "expired or was changed" in response.get_data(as_text=True)
    assert called == []
    with oauth.application.app_context():
        assert _users() == []


def test_google_callback_creates_and_logs_in_a_workspace_user(oauth, monkeypatch):
    monkeypatch.setattr(google, "profile_from_code", lambda code, redirect_uri: {
        "email": "teacher@nemsu.edu.ph", "name": "Teacher", "sub": "google-1",
    })
    oauth.get("/auth/google?next=/dashboard/history")
    with oauth.session_transaction() as browser_session:
        state = browser_session["google_oauth_state"]
    response = oauth.get(f"/auth/google/callback?code=abc&state={state}")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/dashboard/history")
    assert response.headers["Cache-Control"] == "no-store"
    with oauth.application.app_context():
        assert _users() == [("teacher@nemsu.edu.ph", "USER")]
    with oauth.session_transaction() as browser_session:
        assert "_user_id" in browser_session
        assert browser_session.get("onboarding_complete") is True
        assert browser_session.get("experience_level") == "beginner"
        assert browser_session.get("language") == "en"


def test_google_callback_creates_and_logs_in_a_gmail_user(oauth, monkeypatch):
    monkeypatch.setattr(google, "profile_from_code", lambda code, redirect_uri: {
        "email": "person@gmail.com", "name": "Gmail Person", "sub": "google-gmail-1",
    })
    oauth.get("/auth/google")
    with oauth.session_transaction() as browser_session:
        state = browser_session["google_oauth_state"]
    response = oauth.get(f"/auth/google/callback?code=abc&state={state}")
    assert response.status_code == 302
    with oauth.application.app_context():
        assert _users() == [("person@gmail.com", "USER")]
    with oauth.session_transaction() as browser_session:
        assert "_user_id" in browser_session
        assert browser_session.get("onboarding_complete") is True
        assert browser_session.get("experience_level") == "beginner"
        assert browser_session.get("language") == "en"


def test_google_callback_refuses_a_profile_error(oauth, monkeypatch):
    def refuse(code, redirect_uri):
        raise google.GoogleAuthError("Use an approved email account: @nemsu.edu.ph, @gmail.com.")

    monkeypatch.setattr(google, "profile_from_code", refuse)
    oauth.get("/auth/google")
    with oauth.session_transaction() as browser_session:
        state = browser_session["google_oauth_state"]
    html = oauth.get(
        f"/auth/google/callback?code=abc&state={state}", follow_redirects=True
    ).get_data(as_text=True)
    assert "approved email account" in html
    with oauth.application.app_context():
        assert _users() == []


def test_google_login_without_keys_hides_the_setup_notice_from_users(oauth):
    app = oauth.application
    app.config["GOOGLE_CLIENT_ID"] = ""
    app.config["GOOGLE_CLIENT_SECRET"] = ""
    previous_debug = app.config.get("DEBUG")
    app.config["DEBUG"] = False
    try:
        html = oauth.get("/auth/google", follow_redirects=True).get_data(as_text=True)
    finally:
        app.config["DEBUG"] = previous_debug
    assert "not configured yet" not in html and "GOOGLE_CLIENT_ID" not in html
    assert "Continue with Google" not in html


def test_google_login_without_keys_shows_a_setup_notice_in_debug(oauth):
    app = oauth.application
    app.config["GOOGLE_CLIENT_ID"] = ""
    app.config["GOOGLE_CLIENT_SECRET"] = ""
    previous_debug = app.config.get("DEBUG")
    app.config["DEBUG"] = True
    try:
        html = oauth.get("/auth/google", follow_redirects=True).get_data(as_text=True)
    finally:
        app.config["DEBUG"] = previous_debug
    assert "not configured yet" in html and "GOOGLE_CLIENT_ID" in html
    assert "Continue with Google" not in html


def test_password_fallback_can_be_disabled(oauth):
    oauth.application.config["LOCAL_LOGIN_ENABLED"] = False
    html = oauth.get("/login").get_data(as_text=True)
    assert "Continue with Google" in html
    assert "Temporary password access" not in html
    assert "Password sign-in is disabled" in html
    response = oauth.post("/register", data={
        "name": "Student", "email": "student@nemsu.edu.ph",
        "password": "password123", "confirm": "password123", "privacy": "y",
    })
    assert response.status_code == 302 and "/login" in response.headers["Location"]
