"""Google sign-in helpers: approved domains, OAuth URL and verified profile."""
from urllib.parse import parse_qs, urlparse

import pytest

from services import google_auth_service as google


@pytest.fixture
def auth_config(client):
    app = client.application
    keys = ("GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET", "WORKSPACE_DOMAINS", "LOCAL_LOGIN_ENABLED")
    original = {key: app.config.get(key) for key in keys}
    app.config.update(
        GOOGLE_CLIENT_ID="client-id.apps.googleusercontent.com",
        GOOGLE_CLIENT_SECRET="client-secret",
        WORKSPACE_DOMAINS=("nemsu.edu.ph",),
    )
    with app.app_context():
        yield app
    app.config.update(original)


def test_configuration_and_domain_filter(auth_config):
    app = auth_config
    with app.app_context():
        assert google.configured() is True
        assert google.domain_labels() == "@nemsu.edu.ph, @gmail.com"
        assert google.is_allowed_email("Student@NEMSU.edu.ph") is True
        assert google.is_allowed_email("student@gmail.com") is True
        assert google.is_allowed_email("student@nemsu.edu.ph.evil.com") is False
        assert google.is_allowed_email("not-an-email") is False
        app.config["GOOGLE_CLIENT_SECRET"] = ""
        assert google.configured() is False


def test_authorize_url_allows_account_selection_without_workspace_domain_lock(auth_config):
    with auth_config.app_context():
        url = google.authorize_url("state-123", "https://example.com/auth/google/callback")
    parts = urlparse(url)
    query = parse_qs(parts.query)
    assert parts.netloc == "accounts.google.com"
    assert query["client_id"] == ["client-id.apps.googleusercontent.com"]
    assert query["state"] == ["state-123"]
    assert "hd" not in query
    assert "openid" in query["scope"][0]
    assert query["redirect_uri"] == ["https://example.com/auth/google/callback"]


def test_code_is_exchanged_for_a_verified_organization_profile(auth_config, monkeypatch):
    calls = []

    def fake_request(url, data=None, headers=None):
        calls.append((url, data, headers))
        if url == google.TOKEN_ENDPOINT:
            return {"access_token": "one-time-token"}
        return {
            "email": "Student@NEMSU.edu.ph", "email_verified": True,
            "hd": "nemsu.edu.ph", "name": "  Student  One  ", "sub": "google-123",
        }

    monkeypatch.setattr(google, "_request", fake_request)
    with auth_config.app_context():
        identity = google.profile_from_code("the-code", "https://example.com/callback")

    assert identity == {
        "email": "student@nemsu.edu.ph", "name": "Student One", "sub": "google-123",
    }
    assert len(calls) == 2
    assert b"client_secret=client-secret" in calls[0][1]
    assert calls[1][2]["Authorization"] == "Bearer one-time-token"


def test_code_is_exchanged_for_a_verified_gmail_profile(auth_config, monkeypatch):
    def fake_request(url, data=None, headers=None):
        if url == google.TOKEN_ENDPOINT:
            return {"access_token": "one-time-token"}
        return {
            "email": "Person@gmail.com", "email_verified": True,
            "name": "Gmail Person", "sub": "google-gmail-1",
        }

    monkeypatch.setattr(google, "_request", fake_request)
    with auth_config.app_context():
        identity = google.profile_from_code("the-code", "https://example.com/callback")
    assert identity == {
        "email": "person@gmail.com", "name": "Gmail Person", "sub": "google-gmail-1",
    }


@pytest.mark.parametrize("profile, message", [
    ({"email": "student@nemsu.edu.ph", "email_verified": False}, "not verified"),
    ({"email": "student@other.edu", "email_verified": True}, "approved email"),
    ({"email": "student@nemsu.edu.ph", "email_verified": True, "hd": "other.edu"}, "approved email"),
])
def test_unverified_or_wrong_domain_profiles_are_refused(auth_config, monkeypatch, profile, message):
    def fake_request(url, data=None, headers=None):
        return {"access_token": "token"} if url == google.TOKEN_ENDPOINT else profile

    monkeypatch.setattr(google, "_request", fake_request)
    with auth_config.app_context(), pytest.raises(google.GoogleAuthError, match=message):
        google.profile_from_code("the-code", "https://example.com/callback")


def test_missing_token_is_refused(auth_config, monkeypatch):
    monkeypatch.setattr(google, "_request", lambda *a, **k: {"error": "bad code"})
    with auth_config.app_context(), pytest.raises(google.GoogleAuthError, match="did not confirm"):
        google.profile_from_code("bad-code", "https://example.com/callback")
