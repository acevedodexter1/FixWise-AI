from urllib.parse import urlparse

from conftest import page, start
from extensions import db
from models import Feedback, TroubleshootingSession, User
from services import decision_tree_service as tree


def _user(email="account@example.com", password="password123"):
    user = User(name="Test User", email=email)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    return user


def test_password_can_be_changed_only_with_current_password(client):
    with client.application.app_context():
        _user()
    client.post("/login", data={"email": "account@example.com", "password": "password123"})

    denied = client.post("/account/password", data={
        "current_password": "wrong-password", "password": "newpassword456", "confirm": "newpassword456",
    })
    assert denied.status_code == 200
    accepted = client.post("/account/password", data={
        "current_password": "password123", "password": "newpassword456", "confirm": "newpassword456",
    })
    assert accepted.status_code == 302
    with client.application.app_context():
        user = User.query.filter_by(email="account@example.com").one()
        assert user.check_password("newpassword456")


def test_login_form_submits_credentials_and_establishes_authenticated_session(anonymous_client):
    client = anonymous_client
    with client.application.app_context():
        _user()
    login_page = client.get("/login").get_data(as_text=True)
    assert '<form method="post" class="auth-form"' in login_page
    assert 'type="submit"' in login_page and 'name="password"' in login_page

    response = client.post("/login", data={
        "email": "account@example.com", "password": "password123",
    }, follow_redirects=True)
    assert response.status_code == 200
    assert 'id="chat-welcome"' in response.get_data(as_text=True)
    with client.session_transaction() as browser_session:
        assert "_user_id" in browser_session
        assert browser_session.get("onboarding_complete") is True
        assert browser_session.get("experience_level") == "beginner"
        assert browser_session.get("language") == "en"


def test_login_still_completes_if_optional_feedback_table_is_missing(client):
    with client.application.app_context():
        _user()
        Feedback.__table__.drop(db.engine)
    response = client.post("/login", data={
        "email": "account@example.com", "password": "password123",
    }, follow_redirects=True)
    assert response.status_code == 200
    assert 'id="chat-welcome"' in response.get_data(as_text=True)
    with client.session_transaction() as browser_session:
        assert "_user_id" in browser_session
        assert browser_session.get("onboarding_complete") is True


def test_new_account_is_sent_directly_to_the_conversation_dashboard(anonymous_client):
    client = anonymous_client
    with client.session_transaction() as browser_session:
        browser_session["onboarding_complete"] = True
        browser_session["experience_level"] = "beginner"
        browser_session["language"] = "tl"
    response = client.post("/register", data={
        "name": "New User", "email": "new-account@example.com",
        "password": "password123", "confirm": "password123", "privacy": "y",
    }, follow_redirects=True)
    assert 'id="chat-welcome"' in response.get_data(as_text=True)
    assert "Choose your guidance level" not in response.get_data(as_text=True)
    assert "Choose your language" not in response.get_data(as_text=True)
    with client.session_transaction() as browser_session:
        assert browser_session.get("onboarding_complete") is True
        assert browser_session.get("experience_level") == "beginner"
        assert browser_session.get("language") in ("en", "ceb", "tl")


def test_password_reset_is_generic_expires_and_is_invalidated_after_use(anonymous_client, monkeypatch):
    client = anonymous_client
    with client.application.app_context():
        _user()
    sent = {}

    def capture(user, token):
        sent["token"] = token
        return True

    monkeypatch.setattr("routes.auth._send_reset_email", capture)
    response = client.post("/forgot-password", data={"email": "account@example.com"}, follow_redirects=True)
    assert "If an account uses that email" in response.get_data(as_text=True)
    assert sent["token"]

    reset = client.post(f"/reset-password/{sent['token']}", data={
        "password": "resetpassword789", "confirm": "resetpassword789",
    })
    assert reset.status_code == 302 and urlparse(reset.headers["Location"]).path == "/login"
    replay = client.get(f"/reset-password/{sent['token']}", follow_redirects=True)
    assert "invalid or has expired" in replay.get_data(as_text=True)
    with client.application.app_context():
        assert User.query.filter_by(email="account@example.com").one().check_password("resetpassword789")


def test_feedback_is_only_available_after_a_resolved_result_and_is_not_public(client):
    # A current step has no feedback form.
    start(client, "my laptop will not charge")
    assert "How did this fix go?" not in page(client)
    client.post("/troubleshoot/answer", data={"choice": "0"})
    client.post("/troubleshoot/answer", data={"choice": "fixed"})
    form_page = page(client)
    assert "How did this fix go?" in form_page
    assert "Optional. Your feedback helps us improve alalAI and is not shown publicly." in form_page
    assert "will appear on the welcome page" not in form_page

    response = client.post(
        "/troubleshoot/feedback",
        data={"rating": "5", "comment": "Clear steps and a quick fix."},
        follow_redirects=True,
    )
    result_page = response.get_data(as_text=True)
    assert "Thanks for your review" in result_page
    assert "Your feedback helps us improve alalAI." in result_page
    assert "helps other people decide" not in result_page
    with client.application.app_context():
        review = Feedback.query.one()
        assert review.rating == 5 and review.comment == "Clear steps and a quick fix."
    dashboard = client.get("/").get_data(as_text=True)
    assert 'id="chat-welcome"' in dashboard
    visitor = client.application.test_client()
    public_home = visitor.get("/").get_data(as_text=True)
    assert "Clear steps and a quick fix." not in public_home
    assert "What users say" not in public_home


def test_feedback_endpoint_rejects_non_resolved_sessions(client):
    start(client, "my laptop will not charge")
    response = client.post("/troubleshoot/feedback", data={"rating": "5", "comment": "Not eligible"})
    assert response.status_code == 302
    with client.application.app_context():
        assert Feedback.query.count() == 0
