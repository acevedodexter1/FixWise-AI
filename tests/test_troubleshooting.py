import copy

import pytest

from conftest import page, start
from extensions import db
from models import TroubleshootingAnswer, TroubleshootingSession, TroubleshootingStep
from services import decision_tree_service as tree
from services import ai_service


CATEGORIES = ["display", "network", "audio", "performance", "usb",
              "input", "bluetooth", "battery", "storage", "overheating", "malware_popups"]


def _category(**overrides):
    data = {
        "category": "demo", "label": "Demo", "prefix": "z_", "pick_label": "Demo problem",
        "keywords": ["demo"], "start": "z_start",
        "nodes": {
            "z_start": {"type": "step", "title": "T", "do": "D", "why": "W", "expect": "E",
                        "fixed": "z_done", "not_fixed": "z_pro"},
            "z_done": {"type": "resolved", "cause": "C", "learn": "L"},
            "z_pro": {"type": "escalate", "reason": "R", "causes": ["X"]},
        },
    }
    data.update(overrides)
    return data


# ---------- the knowledge base itself ----------

def test_real_knowledge_base_is_valid():
    assert set(CATEGORIES) <= set(tree.START_NODES)
    assert "x_hazard" in tree.TREE and "x_scope" in tree.TREE
    for start_node in tree.START_NODES.values():
        assert tree.steps_remaining(start_node) > 0


def test_valid_category_builds():
    built, starts, labels, _, _ = tree.build_knowledge_base([_category()])
    assert starts["demo"] == "z_start" and labels["demo"] == "Demo"
    assert built["pick"]["options"][0]["next"] == "z_start"


def test_missing_target_is_rejected():
    data = _category()
    data["nodes"]["z_start"]["not_fixed"] = "z_nowhere"
    with pytest.raises(tree.TreeError, match="missing node"):
        tree.build_knowledge_base([data])


def test_loop_is_rejected():
    data = _category()
    data["nodes"]["z_second"] = {"type": "step", "title": "T", "do": "D", "why": "W", "expect": "E",
                                 "fixed": "z_pro", "not_fixed": "z_start"}
    data["nodes"]["z_start"]["not_fixed"] = "z_second"
    with pytest.raises(tree.TreeError, match="loop"):
        tree.build_knowledge_base([data])


def test_unreachable_node_is_rejected():
    data = _category()
    data["nodes"]["z_orphan"] = copy.deepcopy(data["nodes"]["z_done"])
    with pytest.raises(tree.TreeError, match="never be reached"):
        tree.build_knowledge_base([data])


def test_missing_field_and_wrong_prefix_are_rejected():
    data = _category()
    del data["nodes"]["z_start"]["expect"]
    with pytest.raises(tree.TreeError, match="missing 'expect'"):
        tree.build_knowledge_base([data])
    bad = _category(nodes={"a_start": _category()["nodes"]["z_done"]}, start="a_start")
    with pytest.raises(tree.TreeError, match="must start with"):
        tree.build_knowledge_base([bad])


def test_duplicate_prefix_is_rejected():
    with pytest.raises(tree.TreeError, match="already used"):
        tree.build_knowledge_base([_category(), _category(category="other")])


def test_keyword_detection_matches_word_starts():
    assert tree.detect_category("my wifi shows connected but websites won't open") == "network"
    assert tree.detect_category("there is no sound from my speakers") == "audio"
    assert tree.detect_category("I want to change my wallpaper") == "unknown"  # 'change' is not 'hang'


# ---------- guest flow through the routes ----------

def test_guest_resolves_network_problem(client):
    html = start(client, "my wifi shows connected but websites won't open")
    assert "Does your computer say it is connected to Wi-Fi?" in html
    client.post("/troubleshoot/answer", data={"choice": "0"})  # Yes, connected
    client.post("/troubleshoot/answer", data={"choice": "0"})  # other devices work
    assert "ipconfig /flushdns" in page(client)
    client.post("/troubleshoot/answer", data={"choice": "fixed"})
    assert "A temporary DNS problem." in page(client)


def test_already_tried_skips_the_step(client):
    start(client, "there is no sound from my speakers")
    client.post("/troubleshoot/answer", data={"choice": "1"})       # not after plugging anything in
    assert "Check volume and mute" in page(client)
    client.post("/troubleshoot/answer", data={"choice": "tried"})
    html = page(client)
    assert "Choose the correct output device" in html
    assert "Already tried (skipped)" in html


def test_chat_reply_form_is_available_and_local_exact_answers_advance(client):
    html = start(client, "my laptop screen is black")
    assert 'action="/troubleshoot/reply"' in html
    assert 'class="msg bot msg-latest question-bubble"' in html
    assert 'name="message"' in html and "?v=studio-2" in html
    assert 'data-chat-mic' in html and "Your browser may process microphone audio" in html

    response = client.post(
        "/troubleshoot/reply",
        data={"message": "The laptop stays on, but its built-in screen is blank"},
        follow_redirects=True,
    )
    assert response.status_code == 200
    with client.session_transaction() as browser_session:
        assert browser_session["ts"]["node"] == "d_lap_bright"
        assert browser_session["ts"]["history"][-1]["reply_text"] == (
            "The laptop stays on, but its built-in screen is blank"
        )
    assert "The laptop stays on, but its built-in screen is blank" in response.get_data(as_text=True)


def test_chat_reply_submits_the_rendered_guard_fields(client):
    """A real browser posts the hidden node/revision values from the form."""
    start(client, "my laptop screen is black")
    with client.session_transaction() as browser_session:
        ts = browser_session["ts"]

    response = client.post(
        "/troubleshoot/reply",
        data={
            "expected_node": ts["node"],
            "revision": str(ts["revision"]),
            "message": "The laptop stays on, but its built-in screen is blank",
        },
        follow_redirects=True,
    )
    assert response.status_code == 200
    with client.session_transaction() as browser_session:
        assert browser_session["ts"]["node"] == "d_lap_bright"


def test_chat_reply_uses_ai_to_map_natural_language_to_a_tree_choice(client, monkeypatch):
    start(client, "my laptop screen is black")
    monkeypatch.setitem(client.application.config, "AI_API_KEY", "test-key")
    monkeypatch.setattr(ai_service, "_call_model", lambda *args, **kwargs: '{"choice":"1"}')

    response = client.post(
        "/troubleshoot/reply",
        data={"message": "The power light keeps changing and it will not stay on"},
        follow_redirects=True,
    )
    assert response.status_code == 200
    with client.session_transaction() as browser_session:
        assert browser_session["ts"]["node"] == "d_power_check"
        assert browser_session["ts"]["history"][-1]["answer"] == (
            "The power light changes or goes off, or the laptop shuts down again"
        )


def test_unclear_chat_reply_keeps_draft_and_current_question(client):
    html = start(client, "my laptop screen is black")
    response = client.post(
        "/troubleshoot/reply",
        data={"message": "What does this question mean?"},
        follow_redirects=True,
    )
    assert "match that to an answer" in response.get_data(as_text=True)
    assert 'value="What does this question mean?"' not in response.get_data(as_text=True)
    assert ">What does this question mean?</textarea>" in response.get_data(as_text=True)
    with client.session_transaction() as browser_session:
        assert browser_session["ts"]["node"] == "d_start"
        assert browser_session["ts"]["reply_draft"] == "What does this question mean?"


def test_local_free_form_understands_tagalog_without_ai(client):
    start(client, "my laptop screen is black")
    response = client.post(
        "/troubleshoot/reply",
        data={"message": "Oo, naka-on pa ang ilaw pero itim ang screen"},
        follow_redirects=True,
    )
    assert response.status_code == 200
    with client.session_transaction() as browser_session:
        assert browser_session["ts"]["node"] == "d_lap_bright"
        assert not browser_session["ts"].get("reply_draft")


def test_ai_failure_falls_back_to_local_reply_matching(client, monkeypatch):
    start(client, "my laptop screen is black")
    client.post("/troubleshoot/answer", data={"choice": "1"})  # power check step
    monkeypatch.setitem(client.application.config, "AI_API_KEY", "test-key")

    def no_credit(*args, **kwargs):
        raise ValueError("AI credit exhausted")

    monkeypatch.setattr(ai_service, "_call_model", no_credit)
    response = client.post(
        "/troubleshoot/reply",
        data={"message": "Hindi pa gumagana"},
        follow_redirects=True,
    )
    assert response.status_code == 200
    with client.session_transaction() as browser_session:
        assert browser_session["ts"]["node"] == "d_pro_general"


def test_step_reply_understands_that_user_already_tried_it(client):
    start(client, "my laptop screen is black")
    client.post("/troubleshoot/answer", data={"choice": "1"})  # power check step

    response = client.post(
        "/troubleshoot/reply",
        data={"message": "Sinubukan ko na ito"},
        follow_redirects=True,
    )
    assert response.status_code == 200
    with client.session_transaction() as browser_session:
        assert browser_session["ts"]["node"] == "d_pro_general"
        assert browser_session["ts"]["history"][-1]["answer"] == "Already tried (skipped)"


def test_unknown_problem_offers_every_category(client):
    html = start(client, "something feels off today")
    assert "I&#39;m not sure yet" in html or "I'm not sure yet" in html
    for option in tree.TREE["pick"]["options"]:
        assert option["label"].replace("'", "&#39;") in html or option["label"] in html


@pytest.mark.parametrize("choice", ["-1", "99", "not-a-number"])
def test_invalid_choice_does_not_move(client, choice):
    start(client, "there is no sound from my speakers")
    before = page(client)
    client.post("/troubleshoot/answer", data={"choice": choice})
    assert page(client) == before


def test_problem_over_1000_characters_is_rejected_before_ai_or_save(client, monkeypatch):
    def unexpected_ai_call(*args, **kwargs):
        raise AssertionError("AI must not run for an invalid problem")

    monkeypatch.setattr("routes.troubleshoot.ai_service.analyze_problem", unexpected_ai_call)
    response = client.post("/troubleshoot", data={"problem": "x" * 1001}, follow_redirects=True)

    assert "1000 characters or fewer" in response.get_data(as_text=True)
    with client.session_transaction() as browser_session:
        assert "ts" not in browser_session
    with client.application.app_context():
        assert TroubleshootingSession.query.count() == 0


def test_post_without_csrf_token_is_rejected(client):
    flask_app = client.application
    flask_app.config["WTF_CSRF_ENABLED"] = True
    try:
        assert client.post("/troubleshoot", data={"problem": "no sound"}).status_code == 400
        assert client.post("/troubleshoot/reply", data={"message": "yes"}).status_code == 400
    finally:
        flask_app.config["WTF_CSRF_ENABLED"] = False


# ---------- every category: a way out and a working fallback ----------

def _walk(category, step_choice):
    """Follow the first option on questions and `step_choice` on steps until the tree ends."""
    node_id = tree.START_NODES[category]
    while tree.TREE[node_id]["type"] in ("question", "step"):
        node = tree.TREE[node_id]
        node_id = node["options"][0]["next"] if node["type"] == "question" else node[step_choice]
    return tree.TREE[node_id]


@pytest.mark.parametrize("category", CATEGORIES)
def test_every_category_can_end_in_a_fix_or_a_referral(category):
    assert _walk(category, "fixed")["type"] == "resolved"
    assert _walk(category, "not_fixed")["type"] == "escalate"


@pytest.mark.parametrize("text, expected", [
    ("my usb flash drive is not detected", "usb"),
    ("my mouse is not responding", "input"),
    ("my bluetooth headphones will not pair", "bluetooth"),
    ("my laptop is not charging", "battery"),
    ("my hard drive is almost full", "storage"),
])
def test_keyword_detection_for_new_categories(text, expected):
    assert tree.detect_category(text) == expected


def test_explicit_usb_detection_routes_to_usb_even_if_ai_says_storage(client, monkeypatch):
    monkeypatch.setitem(client.application.config, "AI_API_KEY", "test-key")
    def classify_as_storage(*args, **kwargs):
        assert args or kwargs
        return {
            "category": "storage",
            "category_confidence": 0.95,
            "low_confidence": False,
            "device_type": "computer",
            "summary": "USB drive is not detected",
            "symptoms": [],
            "possible_causes": [],
            "warning": "",
        }

    monkeypatch.setattr("routes.troubleshoot.ai_service.analyze_problem", classify_as_storage)

    html = start(client, "my USB drive is not detected")

    assert "<h1>USB devices</h1>" in html
    with client.session_transaction() as browser_session:
        assert browser_session["ts"]["category"] == "usb"
        assert browser_session["ts"]["node"] == "u_start"


@pytest.mark.parametrize("text", [
    "my USB drive is almost full",
    "my USB drive can't open files",
    "my laptop is not detected",
])
def test_usb_detection_override_requires_usb_device_and_detection_symptom(text):
    from services import symptom_service

    assert symptom_service.is_usb_detection_problem(text) is False


def test_completed_session_is_saved_before_starting_another(client):
    start(client, "my USB flash drive is not detected")
    for _ in range(20):
        with client.session_transaction() as browser_session:
            node_id = browser_session["ts"]["node"]
        node = tree.TREE[node_id]
        if node["type"] in ("resolved", "escalate"):
            break
        choice = "0" if node["type"] == "question" else "fixed"
        client.post("/troubleshoot/answer", data={"choice": choice})
    else:
        raise AssertionError("the USB troubleshooting interview did not finish")

    result = page(client)
    assert "Saved to your history." in result
    with client.session_transaction() as browser_session:
        assert browser_session["ts"]["db_id"]
    with client.application.app_context():
        saved = TroubleshootingSession.query.one()
        assert saved.status == "RESOLVED"
        assert saved.problem_description == "my USB flash drive is not detected"
        assert saved.category == "usb"
        assert TroubleshootingAnswer.query.filter_by(session_id=saved.id).count() > 0
        assert TroubleshootingStep.query.filter_by(session_id=saved.id).count() > 0

    client.post("/troubleshoot/restart", follow_redirects=True)
    with client.session_transaction() as browser_session:
        assert "ts" not in browser_session

def test_router_card_reaches_the_network_flow(client):
    client.post("/troubleshoot", data={
        "intake_version": "pc-v1", "device_kind": "router", "device_brand": "general",
        "device_model": "Test router", "problem": "my internet is not working",
    })
    assert "Is the router powered on, with its Wi-Fi and internet lights on?" in page(client)


def test_storage_drive_that_may_be_failing_is_referred(client):
    start(client, "my hard drive is making clicking noises")
    client.post("/troubleshoot/answer", data={"choice": "2"})        # slow or clicking
    client.post("/troubleshoot/answer", data={"choice": "1"})        # Warning or Unhealthy
    html = page(client)
    assert "Professional assistance recommended" in html
    assert "Your drive may be failing" in html
