"""P0 checks: SECRET_KEY policy, POST-only state changes, CSRF on logout/restart.

Run from the project root:  pytest tests/test_security_p0.py
Uses in-memory SQLite, so MySQL is not needed. Requires the packages in requirements.txt.
"""
import os

# Must be set before `config` / `app` are imported (Config reads the environment at import time).
os.environ["SECRET_KEY"] = "x" * 40
os.environ["DATABASE_URL"] = "sqlite://"
os.environ.pop("FLASK_DEBUG", None)

import pytest  # noqa: E402

from config import resolve_secret_key  # noqa: E402


def _fails(env):
    with pytest.raises(RuntimeError):
        resolve_secret_key(env)


def test_secret_key_required_outside_debug():
    _fails({})
    _fails({"SECRET_KEY": "dev-only-change-me"})
    _fails({"SECRET_KEY": "too-short"})
    _fails({"FLASK_DEBUG": "0"})


def test_secret_key_accepts_strong_key_and_debug_fallback():
    assert resolve_secret_key({"SECRET_KEY": "k" * 40}) == "k" * 40
    assert resolve_secret_key({"FLASK_DEBUG": "1"})  # throwaway dev key only in debug


@pytest.fixture()
def client():
    from app import create_app

    app = create_app()
    app.config.update(TESTING=True)  # CSRF stays ON (WTF_CSRF_ENABLED is not disabled)
    return app.test_client()


@pytest.mark.parametrize("path", ["/logout", "/troubleshoot/restart"])
def test_state_changing_routes_reject_get(client, path):
    assert client.get(path).status_code == 405


def test_save_and_restart_get_does_not_change_state(client):
    with client.session_transaction() as s:
        s["ts"] = {"node": "x", "history": [], "db_id": None}
    resp = client.get("/troubleshoot/save-and-restart")
    assert resp.status_code == 302 and "/login" in resp.headers["Location"]
    with client.session_transaction() as s:
        assert s.get("ts") is not None  # guest session was not cleared by a GET


@pytest.mark.parametrize("path", ["/logout", "/troubleshoot/restart", "/troubleshoot/save-and-restart"])
def test_post_without_csrf_token_is_rejected(client, path):
    assert client.post(path).status_code == 400
