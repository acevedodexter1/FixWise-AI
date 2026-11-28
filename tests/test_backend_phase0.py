"""Regressions for the backend state/safety/persistence bugs found in the Phase 0 audit."""
import pytest

from conftest import page, start
from extensions import db
from models import Feedback, TroubleshootingSession, User
from routes.auth import _safe_next
from services import decision_tree_service as tree
from services import troubleshooting_service as store


def _login(client, email="backend@example.com"):
    with client.application.app_context():
        if not User.query.filter_by(email=email).first():
            user = User(name="Backend Test", email=email)
            user.set_password("password123")
            db.session.add(user)
            db.session.commit()
    response = client.post(
        "/login", data={"email": email, "password": "password123"}, follow_redirects=True
    )
    assert response.status_code == 200


def _finish(client):
    for _ in range(40):
        with client.session_transaction() as browser_session:
            node_id = browser_session["ts"]["node"]
        node = tree.TREE[node_id]
        if node["type"] in ("resolved", "escalate"):
            return
        choice = "0" if node["type"] == "question" else "fixed"
        response = client.post("/troubleshoot/answer", data={"choice": choice})
        assert response.status_code == 302
    raise AssertionError("the interview did not finish")


def _state(client):
    with client.session_transaction() as browser_session:
        ts = browser_session["ts"]
    return ts["node"], len(ts["history"]), ts.get("revision")


def test_referral_does_not_wait_for_brand_or_model(client):
    start(client, "may sunog ang laptop ko", device_brand="", device_model="")
    with client.session_transaction() as browser_session:
        assert browser_session["ts"]["node"] == "x_hazard"
        assert browser_session["ts"]["brand_key"] == "general"
        assert not browser_session["ts"].get("device_info")


def test_mid_session_hazard_stops_the_guided_steps(client):
    start(client, "my laptop screen is black")
    before = _state(client)[0]
    html = client.post(
        "/troubleshoot/reply",
        data={"message": "The battery looks swollen and it is smoking"},
        follow_redirects=True,
    ).get_data(as_text=True)
    assert "Professional assistance recommended" in html
    assert _state(client)[0] == "x_hazard"
    assert before != "x_hazard"


def test_stale_tab_answer_is_rejected(client):
    html = start(client, "there is no sound from my speakers")
    assert 'name="expected_node"' in html and 'name="revision"' in html
    with client.session_transaction() as browser_session:
        ts = browser_session["ts"]
        stale = {"expected_node": ts["node"], "revision": ts["revision"], "choice": "0"}
    assert client.post("/troubleshoot/answer", data=stale).status_code == 302
    advanced = _state(client)
    assert advanced[0] != stale["expected_node"]

    response = client.post(
        "/troubleshoot/answer",
        data={"expected_node": stale["expected_node"], "revision": stale["revision"], "choice": "1"},
        follow_redirects=True,
    )
    assert "out of date" in response.get_data(as_text=True)
    assert _state(client) == advanced


def test_db_failure_does_not_advance_browser(client, monkeypatch):
    _login(client)
    start(client, "there is no sound from my speakers")
    before = _state(client)
    monkeypatch.setattr(store, "record_progress", lambda *args, **kwargs: False)
    response = client.post("/troubleshoot/answer", data={"choice": "0"}, follow_redirects=True)
    assert "We couldn&#39;t save that answer" in response.get_data(as_text=True)
    assert _state(client) == before
    with client.application.app_context():
        row = TroubleshootingSession.query.one()
        assert len(row.answers) == 0 and row.current_node == before[0]


def test_cross_category_interview_is_saved_as_it_is_answered(client):
    start(client, "laptop shows a blue screen")
    # w_start option 4 crosses into the display tree, so the final category is not the start.
    client.post("/troubleshoot/answer", data={"choice": "4"})
    assert tree.category_of(_state(client)[0]) == "display"
    _finish(client)
    with client.application.app_context():
        row = TroubleshootingSession.query.one()
        assert row.status == "RESOLVED"
        assert row.category == "display"
        assert len(row.answers) + len(row.steps) > 0


def test_router_interview_is_saved_with_network_category(client):
    client.post("/troubleshoot", data={
        "intake_version": "pc-v1",
        "device_kind": "router",
        "router_brand": "general",
        "router_model": "Test router",
        "problem": "walang net",
    })
    assert _state(client)[0] == "n_router_start"
    _finish(client)
    with client.application.app_context():
        row = TroubleshootingSession.query.one()
        assert row.status in ("RESOLVED", "ESCALATED")
        assert row.category == "network"
        assert len(row.answers) + len(row.steps) > 0

def test_resumed_session_can_still_leave_feedback(client):
    _login(client, "feedback@example.com")
    start(client, "there is no sound from my speakers")
    client.post("/troubleshoot/answer", data={"choice": "0"})
    with client.application.app_context():
        db_id = TroubleshootingSession.query.one().id
    client.get(f"/dashboard/session/{db_id}/resume")
    _finish(client)
    response = client.post(
        "/troubleshoot/feedback", data={"rating": "5", "comment": "malinaw"}, follow_redirects=True
    )
    assert "Thanks for your review" in response.get_data(as_text=True)
    with client.application.app_context():
        assert Feedback.query.filter_by(session_key=f"saved-{db_id}").count() == 1


@pytest.mark.parametrize("target", [
    "//evil.com", "/\\evil.com", "https://evil.com", "/ok\nheader", None,
])
def test_open_redirect_targets_are_rejected(client, target):
    with client.application.test_request_context("/"):
        safe = _safe_next(target)
    assert not safe.startswith("//") and "\\" not in safe and "\n" not in safe
    assert safe.startswith("/")


def test_stale_saved_nodes_do_not_raise_a_server_error(client):
    _login(client, "stale@example.com")
    with client.application.app_context():
        user = User.query.filter_by(email="stale@example.com").one()
        row = TroubleshootingSession(
            user_id=user.id, problem_description="old problem", category="network",
            current_node="removed_by_admin", status="ACTIVE",
        )
        db.session.add(row)
        db.session.commit()
        session_id = row.id

    for path in (
        f"/dashboard/session/{session_id}",
        f"/dashboard/session/{session_id}/resume",
        f"/dashboard/session/{session_id}/report",
        f"/dashboard/session/{session_id}/report.pdf",
    ):
        assert client.get(path).status_code == 404


def test_stale_browser_report_redirects_instead_of_crashing(client):
    start(client, "my laptop screen is black")
    with client.session_transaction() as browser_session:
        stale = browser_session["ts"]
        stale["node"] = "removed_by_admin"
        browser_session["ts"] = stale
    response = client.get("/troubleshoot/report")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/")


def test_logout_and_login_does_not_duplicate_a_saved_session(client):
    _login(client)
    start(client, "my USB flash drive is not detected")
    _finish(client)
    with client.application.app_context():
        assert TroubleshootingSession.query.count() == 1
    client.post("/logout")
    assert "/login" in client.get("/troubleshoot/interview").headers["Location"]
    _login(client)
    assert client.get("/troubleshoot/interview").status_code == 200
    with client.application.app_context():
        assert TroubleshootingSession.query.count() == 1