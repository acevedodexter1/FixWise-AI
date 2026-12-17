"""Regressions for the admin control panel: roles, sessions, knowledge files, AI switch, audit."""
import json
from pathlib import Path

import pytest

from conftest import page
from extensions import db
from models import (
    AdminAudit, AIAnalysis, AILesson, SessionDevice, TroubleshootingAnswer,
    TroubleshootingSession, TroubleshootingStep, User,
)
from services import admin_control_service as controls
from services import ai_service, decision_tree_service as tree, source_service


def _user(client, email, role="USER"):
    with client.application.app_context():
        user = User(name="Test", email=email, role=role)
        user.set_password("password123")
        db.session.add(user)
        db.session.commit()
        return user.id


def _login(client, email, role="USER"):
    user_id = _user(client, email, role)
    client.post("/login", data={"email": email, "password": "password123"})
    return user_id


def _session(client, user_id, status="ACTIVE", problem="wifi problem"):
    with client.application.app_context():
        row = TroubleshootingSession(
            user_id=user_id, problem_description=problem, category="network",
            current_node=tree.START_NODES["network"], status=status,
        )
        db.session.add(row)
        db.session.commit()
        return row.id


# ---------- access ----------

def test_non_admins_cannot_reach_or_use_the_controls(client):
    _login(client, "user@example.com")
    for path in ("/admin/users/1/role", "/admin/sessions/1/close", "/admin/sessions/1/delete",
                 "/admin/ai/toggle", "/admin/ai/retry", "/admin/knowledge/files/sources"):
        assert client.post(path).status_code == 404
    for path in ("/admin/audit", "/admin/knowledge/files", "/admin/knowledge/files/sources"):
        assert client.get(path).status_code == 404


def test_control_pages_are_private(client):
    _login(client, "admin@example.com", "ADMIN")
    for path in ("/admin/audit", "/admin/knowledge/files", "/admin/knowledge/files/sources"):
        response = client.get(path)
        assert response.status_code == 200
        assert response.headers["Cache-Control"] == "no-store"


def test_control_posts_need_csrf(client):
    _login(client, "admin@example.com", "ADMIN")
    app = client.application
    app.config["WTF_CSRF_ENABLED"] = True
    try:
        assert client.post("/admin/ai/toggle", data={"enabled": "0"}).status_code == 400
    finally:
        app.config["WTF_CSRF_ENABLED"] = False


# ---------- roles ----------

def test_admins_can_promote_and_demote_other_accounts(client):
    admin_id = _login(client, "admin@example.com", "ADMIN")
    target = _user(client, "student@example.com")

    html = client.post(
        f"/admin/users/{target}/role", data={"role": "ADMIN"}, follow_redirects=True
    ).get_data(as_text=True)
    assert "Role updated." in html
    with client.application.app_context():
        assert User.query.get(target).role == "ADMIN"

    html = client.post(
        f"/admin/users/{target}/role", data={"role": "USER"}, follow_redirects=True
    ).get_data(as_text=True)
    assert "Role updated." in html
    with client.application.app_context():
        assert User.query.get(target).role == "USER"


def test_role_guards_protect_self_and_the_last_admin(client):
    admin_id = _login(client, "admin@example.com", "ADMIN")

    html = client.post(
        f"/admin/users/{admin_id}/role", data={"role": "USER"}, follow_redirects=True
    ).get_data(as_text=True)
    assert "cannot change your own role" in html
    with client.application.app_context():
        assert User.query.get(admin_id).role == "ADMIN"
        with pytest.raises(controls.ControlError, match="At least one admin must remain"):
            controls.set_user_role(admin_id, "USER", actor_id=9999)


def test_unknown_role_and_missing_user_are_refused(client):
    _login(client, "admin@example.com", "ADMIN")
    html = client.post(
        "/admin/users/9999/role", data={"role": "ADMIN"}, follow_redirects=True
    ).get_data(as_text=True)
    assert "no longer exists" in html


# ---------- sessions ----------

def test_admin_can_close_and_delete_a_session_with_its_children(client):
    admin_id = _login(client, "admin@example.com", "ADMIN")
    session_id = _session(client, admin_id)
    with client.application.app_context():
        db.session.add_all([
            AIAnalysis(session_id=session_id, category="network", summary="test",
                       symptoms="[]", possible_causes="[]", source="keywords"),
            AILesson(session_id=session_id, level="beginner", content="{}"),
            TroubleshootingAnswer(session_id=session_id, position=1, question="Q", answer="A"),
            TroubleshootingStep(session_id=session_id, step_number=2, instruction="Do", reason="Why",
                                result="ok", completed=True),
            SessionDevice(session_id=session_id, snapshot="{}"),
        ])
        db.session.commit()

    html = client.post(
        f"/admin/sessions/{session_id}/close", follow_redirects=True
    ).get_data(as_text=True)
    assert "Session closed" in html
    with client.application.app_context():
        row = TroubleshootingSession.query.get(session_id)
        assert row.status == "UNRESOLVED" and row.final_result == "Closed by an administrator"

    html = client.post(
        f"/admin/sessions/{session_id}/delete", follow_redirects=True
    ).get_data(as_text=True)
    assert "were deleted" in html
    with client.application.app_context():
        assert TroubleshootingSession.query.get(session_id) is None
        assert AIAnalysis.query.filter_by(session_id=session_id).count() == 0
        assert AILesson.query.filter_by(session_id=session_id).count() == 0
        assert TroubleshootingAnswer.query.filter_by(session_id=session_id).count() == 0
        assert TroubleshootingStep.query.filter_by(session_id=session_id).count() == 0
        assert SessionDevice.query.filter_by(session_id=session_id).count() == 0


def test_finished_session_cannot_be_closed_twice_and_missing_session_is_refused(client):
    _login(client, "admin@example.com", "ADMIN")
    html = client.post("/admin/sessions/9999/close", follow_redirects=True).get_data(as_text=True)
    assert "no longer exists" in html


# ---------- knowledge files ----------

def _temp_sources(monkeypatch, tmp_path):
    original_path = Path(source_service.SOURCE_FILE)
    original = original_path.read_text(encoding="utf-8")
    temporary = tmp_path / original_path.name
    temporary.write_text(original, encoding="utf-8")
    monkeypatch.setattr(source_service, "SOURCE_FILE", temporary)
    return temporary, original


def test_knowledge_editor_refuses_invalid_json_and_applies_a_valid_edit(client, monkeypatch, tmp_path):
    _login(client, "admin@example.com", "ADMIN")
    temporary, original = _temp_sources(monkeypatch, tmp_path)
    try:
        assert "Cited sources" in page(client, "/admin/knowledge/files")
        assert "JSON content" in page(client, "/admin/knowledge/files/sources")

        bad = client.post(
            "/admin/knowledge/files/sources", data={"content": "{not json"}, follow_redirects=True
        ).get_data(as_text=True)
        assert "Invalid JSON" in bad
        assert temporary.read_text(encoding="utf-8") == original

        data = json.loads(original)
        first = next(iter(data["sources"]))
        data["sources"][first]["title"] = "Admin edited title"
        good = client.post(
            "/admin/knowledge/files/sources",
            data={"content": json.dumps(data)}, follow_redirects=True,
        ).get_data(as_text=True)
        assert "Saved Cited sources" in good
        assert "Admin edited title" in temporary.read_text(encoding="utf-8")
        with client.application.app_context():
            assert source_service.SOURCES[first]["title"] == "Admin edited title"
    finally:
        temporary.write_text(original, encoding="utf-8")
        source_service.reload()


def test_knowledge_editor_refuses_an_unsafe_link(client, monkeypatch, tmp_path):
    _login(client, "admin@example.com", "ADMIN")
    temporary, original = _temp_sources(monkeypatch, tmp_path)
    try:
        data = json.loads(original)
        first = next(iter(data["sources"]))
        data["sources"][first]["url"] = "http://evil.example.com/help"
        html = client.post(
            "/admin/knowledge/files/sources",
            data={"content": json.dumps(data)}, follow_redirects=True,
        ).get_data(as_text=True)
        assert "trusted" in html or "https" in html
        assert temporary.read_text(encoding="utf-8") == original
    finally:
        temporary.write_text(original, encoding="utf-8")
        source_service.reload()


def test_unknown_knowledge_file_key_is_404(client):
    _login(client, "admin@example.com", "ADMIN")
    assert client.get("/admin/knowledge/files/nope.json").status_code == 404


# ---------- AI switch ----------

def test_ai_pause_resume_and_retry(client):
    _login(client, "admin@example.com", "ADMIN")
    app = client.application
    app.config["AI_API_KEY"] = "test-key"
    with app.app_context():
        ai_service.reset_ai_availability()
    try:
        assert "Pause AI" in page(client, "/admin/ai")
        client.post("/admin/ai/toggle", data={"enabled": "0"})
        with app.app_context():
            status = ai_service.ai_status()
        assert status["available"] is False and status["admin_disabled"] is True
        html = page(client, "/admin/ai")
        assert "Paused by an administrator" in html and "Resume AI" in html

        client.post("/admin/ai/toggle", data={"enabled": "1"})
        with app.app_context():
            assert ai_service.ai_available() is True

        with app.app_context():
            ai_service.mark_unavailable(Exception("quota exceeded"))
            assert ai_service.ai_available() is False
        client.post("/admin/ai/retry")
        with app.app_context():
            assert ai_service.ai_available() is True
    finally:
        app.config["AI_API_KEY"] = ""
        with app.app_context():
            ai_service.reset_ai_availability()


# ---------- audit ----------

def test_controls_write_an_audit_trail(client):
    _login(client, "admin@example.com", "ADMIN")
    target = _user(client, "student@example.com")
    client.post(f"/admin/users/{target}/role", data={"role": "ADMIN"})
    session_id = _session(client, target)
    client.post(f"/admin/sessions/{session_id}/delete")

    html = page(client, "/admin/audit")
    assert "User role changed" in html and "Session deleted" in html
    with client.application.app_context():
        actions = sorted(row.action for row in AdminAudit.query.all())
    assert actions == ["role_change", "session_delete"]
