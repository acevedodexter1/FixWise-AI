import json
import re

from extensions import db
from models import (
    AIAnalysis,
    AILesson,
    SessionDevice,
    TroubleshootingAnswer,
    TroubleshootingSession,
    TroubleshootingStep,
    User,
)
from services import decision_tree_service as tree
from services.conversation_title_service import generate_title


def _session(client, problem="My laptop has no sound", title=None, user_id=None):
    with client.application.app_context():
        if user_id is None:
            user_id = User.query.filter_by(email="student@nemsu.edu.ph").one().id
        row = TroubleshootingSession(
            user_id=user_id,
            problem_description=problem,
            title=title,
            category="audio",
            current_node=tree.START_NODES["audio"],
        )
        db.session.add(row)
        db.session.commit()
        return row.id


def _shell_props(html):
    match = re.search(
        r'<script id="app-shell-props" type="application/json">(.*?)</script>',
        html,
        re.DOTALL,
    )
    assert match
    return json.loads(match.group(1))


def test_auto_titles_are_descriptive_short_and_skip_generic_openers():
    assert generate_title("Hi, my laptop has no sound.", "audio") == "my laptop has no sound."
    assert generate_title("new chat", "network") == "Internet and network help"
    assert generate_title("conversation", "unknown") == "Computer help request"
    assert len(generate_title("a " + "very " * 30 + "long computer problem", "performance")) <= 80


def test_rename_persists_to_the_database_and_sidebar_after_refresh(client):
    session_id = _session(client)
    response = client.patch(
        f"/dashboard/session/{session_id}",
        json={"title": "Laptop has no sound"},
    )

    assert response.status_code == 200
    assert response.json == {"id": session_id, "title": "Laptop has no sound"}
    with client.application.app_context():
        row = db.session.get(TroubleshootingSession, session_id)
        assert row.title == "Laptop has no sound"
        assert row.problem_description == "My laptop has no sound"

    refreshed = _shell_props(client.get("/").get_data(as_text=True))
    assert any(chat["id"] == session_id and chat["title"] == "Laptop has no sound"
               for chat in refreshed["chats"])
    conversation = client.get(f"/dashboard/session/{session_id}/conversation").get_data(as_text=True)
    assert "<h1>Laptop has no sound</h1>" in conversation
    assert "My laptop has no sound" in conversation


def test_rename_rejects_empty_and_overlong_titles_without_changing_database(client):
    session_id = _session(client)

    for title in ("   ", "x" * 81):
        response = client.patch(f"/dashboard/session/{session_id}", json={"title": title})
        assert response.status_code == 400

    with client.application.app_context():
        assert db.session.get(TroubleshootingSession, session_id).title is None


def test_pin_status_persists_in_database_and_sidebar_after_refresh(client):
    session_id = _session(client, title="Important audio issue")

    pinned = client.patch(f"/dashboard/session/{session_id}", json={"pinned": True})

    assert pinned.status_code == 200
    assert pinned.json == {"id": session_id, "pinned": True}
    with client.application.app_context():
        assert db.session.get(TroubleshootingSession, session_id).pinned is True
    refreshed = _shell_props(client.get("/").get_data(as_text=True))
    assert any(chat["id"] == session_id and chat["pinned"] for chat in refreshed["chats"])

    unpinned = client.patch(f"/dashboard/session/{session_id}", json={"pinned": False})

    assert unpinned.status_code == 200
    with client.application.app_context():
        assert db.session.get(TroubleshootingSession, session_id).pinned is False


def test_history_page_and_search_return_only_the_authenticated_users_chats(client):
    own_session_id = _session(client, problem="Wi-Fi keeps disconnecting", title="Wi-Fi issue")
    with client.application.app_context():
        other = User(name="Other user", email="other@example.com")
        other.set_password("password123")
        db.session.add(other)
        db.session.commit()
        other_user_id = other.id
    other_session_id = _session(
        client,
        problem="Private laptop problem",
        title="Private laptop",
        user_id=other_user_id,
    )

    history = client.get("/dashboard/history")
    own_results = client.get("/dashboard/sessions/search?q=Wi-Fi")
    private_results = client.get("/dashboard/sessions/search?q=Private")
    unauthorized_pin = client.patch(
        f"/dashboard/session/{other_session_id}", json={"pinned": True},
    )

    assert history.status_code == 200
    assert "Wi-Fi issue" in history.get_data(as_text=True)
    assert own_results.status_code == 200
    assert [chat["id"] for chat in own_results.json["chats"]] == [own_session_id]
    assert private_results.status_code == 200
    assert private_results.json["chats"] == []
    assert unauthorized_pin.status_code == 404
    with client.application.app_context():
        assert db.session.get(TroubleshootingSession, other_session_id).pinned is False


def test_users_cannot_rename_or_delete_another_users_conversation(client):
    with client.application.app_context():
        other = User(name="Other user", email="other@example.com")
        other.set_password("password123")
        db.session.add(other)
        db.session.commit()
        other_user_id = other.id
    session_id = _session(client, user_id=other_user_id)

    renamed = client.patch(f"/dashboard/session/{session_id}", json={"title": "Not mine"})
    deleted = client.delete(f"/dashboard/session/{session_id}")

    assert renamed.status_code == 404
    assert deleted.status_code == 404
    with client.application.app_context():
        row = db.session.get(TroubleshootingSession, session_id)
        assert row is not None
        assert row.title is None


def test_delete_removes_session_children_and_clears_active_session(client):
    session_id = _session(client)
    with client.application.app_context():
        db.session.add_all([
            AIAnalysis(session_id=session_id, category="audio"),
            AILesson(session_id=session_id, level="beginner", content="{}"),
            TroubleshootingAnswer(
                session_id=session_id, position=1, question="Question", answer="Answer",
            ),
            TroubleshootingStep(
                session_id=session_id, step_number=2, instruction="Step", result="Tried",
            ),
            SessionDevice(session_id=session_id, snapshot="{}"),
        ])
        db.session.commit()
    with client.session_transaction() as browser_session:
        browser_session["ts"] = {"db_id": session_id, "problem": "My laptop has no sound"}

    response = client.delete(f"/dashboard/session/{session_id}")

    assert response.status_code == 200
    assert response.json == {"id": session_id, "deleted": True}
    with client.application.app_context():
        assert db.session.get(TroubleshootingSession, session_id) is None
        for model in (AIAnalysis, AILesson, TroubleshootingAnswer, TroubleshootingStep, SessionDevice):
            assert db.session.query(model).filter_by(session_id=session_id).count() == 0
    with client.session_transaction() as browser_session:
        assert "ts" not in browser_session
    refreshed = _shell_props(client.get("/").get_data(as_text=True))
    assert all(chat["id"] != session_id for chat in refreshed["chats"])


def test_management_routes_require_csrf(client):
    client.application.config["WTF_CSRF_ENABLED"] = True
    try:
        session_id = _session(client)
        assert client.patch(
            f"/dashboard/session/{session_id}", json={"title": "Renamed"},
        ).status_code == 400
        assert client.delete(f"/dashboard/session/{session_id}").status_code == 400
    finally:
        client.application.config["WTF_CSRF_ENABLED"] = False
