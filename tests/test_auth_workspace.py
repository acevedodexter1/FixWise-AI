"""Workspace-only sign-up, Google OAuth callback and the temporary password fallback."""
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
        for key in ("GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET", "WORKSPACE_DOMAINS", "LOCAL_LOGIN_ENABLED")
    }
    app.config.update(
        GOOGLE_CLIENT_ID="client-id.apps.googleusercontent.com",
        GOOGLE_CLIENT_SECRET="secret",
        WORKSPACE_DOMAINS=("nemsu.edu.ph",),
        LOCAL_LOGIN_ENABLED=True,
    )
    yield client
    app.config.update(original)


def _users():
    return [(user.email, user.role) for user in User.query.order_by(User.id).all()]


def test_registration_only_accepts_workspace_emails(oauth):
    response = oauth.post("/register", data={
        "name": "Student", "email": "student@gmail.com",
        "password": "password123", "confirm": "password123",
    }, follow_redirects=True).get_data(as_text=True)
    assert "Use your workspace email" in response
    with oauth.application.app_context():
        assert _users() == []

    response = oauth.post("/register", data={
        "name": "Student", "email": "student@nemsu.edu.ph",
        "password": "password123", "confirm": "password123",
    }, follow_redirects=True).get_data(as_text=True)
    assert "Welcome, Student!" in response
    with oauth.application.app_context():
        assert _users() == [("student@nemsu.edu.ph", "USER")]


def test_non_workspace_account_cannot_use_password_login(oauth):
    with oauth.application.app_context():
        user = User(name="Old", email="old@gmail.com")
        user.set_password("password123")
        db.session.add(user)
        db.session.commit()
    html = oauth.post("/login", data={
        "email": "old@gmail.com", "password": "password123",
    }, follow_redirects=True).get_data(as_text=True)
    assert "cannot sign in" in html
    with oauth.session_transaction() as browser_session:
        assert "_user_id" not in browser_session


def test_google_login_starts_a_scoped_oauth_round_trip(oauth):
    response = oauth.get("/auth/google?next=/dashboard/history")
    assert response.status_code == 302
    target = urlparse(response.headers["Location"])
    query = parse_qs(target.query)
    assert target.netloc == "accounts.google.com"
    assert query["hd"] == ["nemsu.edu.ph"]
    assert query["state"]
    with oauth.session_transaction() as browser_session:
        state = browser_session["google_oauth_state"]
        assert browser_session["google_oauth_next"] == "/dashboard/history"
    assert state == query["state"][0]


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


def test_google_callback_refuses_a_profile_error(oauth, monkeypatch):
    def refuse(code, redirect_uri):
        raise google.GoogleAuthError("Please use your workspace email: @nemsu.edu.ph.")

    monkeypatch.setattr(google, "profile_from_code", refuse)
    oauth.get("/auth/google")
    with oauth.session_transaction() as browser_session:
        state = browser_session["google_oauth_state"]
    html = oauth.get(
        f"/auth/google/callback?code=abc&state={state}", follow_redirects=True
    ).get_data(as_text=True)
    assert "workspace email" in html
    with oauth.application.app_context():
        assert _users() == []


def test_google_login_without_keys_shows_a_setup_notice(oauth):
    oauth.application.config["GOOGLE_CLIENT_ID"] = ""
    oauth.application.config["GOOGLE_CLIENT_SECRET"] = ""
    html = oauth.get("/auth/google", follow_redirects=True).get_data(as_text=True)
    assert "not configured yet" in html and "GOOGLE_CLIENT_ID" in html
    assert "Continue with Google Workspace" not in html


def test_password_fallback_can_be_disabled(oauth):
    oauth.application.config["LOCAL_LOGIN_ENABLED"] = False
    html = oauth.get("/login").get_data(as_text=True)
    assert "Continue with Google Workspace" in html
    assert "Temporary password access" not in html
    assert "Password sign-in is disabled" in html
    response = oauth.post("/register", data={
        "name": "Student", "email": "student@nemsu.edu.ph",
        "password": "password123", "confirm": "password123",
    })
    assert response.status_code == 302 and "/login" in response.headers["Location"]
