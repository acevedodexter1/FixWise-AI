import os
import secrets
import sys
from pathlib import Path

# Must be set before the app is imported: tests use an in-memory database and never call the AI.
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["SECRET_KEY"] = "test-only-" + secrets.token_hex(32)
os.environ["AI_API_KEY"] = ""
os.environ["OPENAI_API_KEY"] = ""
# Most legacy fixtures use example.com addresses. Production still restricts to
# WORKSPACE_DOMAINS; tests additionally allow this reserved test domain.
os.environ["WORKSPACE_DOMAINS"] = "nemsu.edu.ph,example.com"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest  # noqa: E402

from app import app as flask_app  # noqa: E402
from extensions import db  # noqa: E402
from models import User  # noqa: E402


@pytest.fixture
def anonymous_client():
    """A fresh, signed-out client. Use for login, registration and redirect tests."""
    flask_app.config.update(TESTING=True, WTF_CSRF_ENABLED=False)
    with flask_app.app_context():
        db.drop_all()
        db.create_all()
    return flask_app.test_client()


@pytest.fixture
def client(anonymous_client):
    """The default client is signed in, since guest access has been removed."""
    return sign_in(anonymous_client)


@pytest.fixture
def user_client(client):
    """Explicit name for an authenticated client."""
    return client


def sign_in(client, email="student@nemsu.edu.ph", name="Test User"):
    with client.application.app_context():
        user = User.query.filter_by(email=email).first()
        if user is None:
            user = User(name=name, email=email)
            user.set_password("password123")
            db.session.add(user)
            db.session.commit()
    client.post("/login", data={"email": email, "password": "password123"})
    return client


def page(client, url="/troubleshoot/interview"):
    return client.get(url).get_data(as_text=True)


def start(client, problem, **extra):
    """Start an interview with the now-required brand and model fields filled in."""
    data = {"problem": problem, "device_brand": "general", "device_model": "Test laptop", **extra}
    return client.post("/troubleshoot", data=data, follow_redirects=True).get_data(as_text=True)
