"""Hands-on video guides: validated at startup, linked from the harder steps, never on physical work."""
import copy

import pytest

from services import decision_tree_service as tree
from services import tutorial_service as guides

GOOD_VIDEO = {"kind": "video", "title": "A video", "url": "https://youtu.be/qzpKGFDmd-Y"}
GOOD_SEARCH = {"kind": "search", "title": "A search", "query": "restart print spooler"}

# Steps with a guide, and the guide each one uses.
EXPECTED = {
    "a_driver": "driver_reinstall", "c_driver": "driver_reinstall", "b_driver": "driver_reinstall",
    "ca_driver": "driver_reinstall", "k_driver": "driver_reinstall", "u_devmgr": "driver_reinstall",
    "a_service": "restart_audio_service", "r_spooler": "restart_print_spooler", "r_driver": "reinstall_printer",
    "n_adapter": "restart_wifi_adapter", "n_dns": "flush_dns", "u_disk": "disk_management_drive",
    "p_space": "free_disk_space", "s_sense": "free_disk_space", "s_big": "free_disk_space",
    "w_recovery": "open_recovery", "w_repair": "startup_repair", "w_update": "uninstall_recovery_update",
    "w_restore": "system_restore_recovery", "w_recent": "update_history",
}
# Physical work. Videos about it often show the case being opened, which FixWise never advises.
NO_VIDEO = {"c_port", "k_kb_clean", "p_vent", "w_heat"}


def _file(**guide_overrides):
    guide = {**GOOD_VIDEO, **guide_overrides}
    return {"tutorials": {"demo": {k: v for k, v in guide.items() if v is not None}}}


# --- validating the file -------------------------------------------------------------------------

def test_good_entries_are_accepted():
    guides.validate({"tutorials": {"v": GOOD_VIDEO, "s": GOOD_SEARCH}})


@pytest.mark.parametrize("url", [
    "https://youtu.be/qzpKGFDmd-Y?t=30",
    "https://www.youtube.com/watch?v=qzpKGFDmd-Y",
    "https://www.youtube.com/watch?v=qzpKGFDmd-Y&t=30s",
])
def test_normal_youtube_links_are_accepted(url):
    guides.validate(_file(url=url))


@pytest.mark.parametrize("url", [
    "http://youtu.be/qzpKGFDmd-Y",                    # not https
    "https://youtu.be/short",                         # not an 11 character id
    "https://evil.example/watch?v=qzpKGFDmd-Y",       # not YouTube
    "https://www.youtube.com.evil.example/watch?v=qzpKGFDmd-Y",
    "javascript:alert(1)",
    "https://www.youtube.com/results?search_query=x",  # a search belongs in kind 'search'
    "",
    None,
])
def test_anything_but_a_plain_youtube_video_link_is_rejected(url):
    with pytest.raises(guides.TutorialError):
        guides.validate(_file(url=url))


@pytest.mark.parametrize("data", [
    {}, {"tutorials": {}}, {"tutorials": []}, {"tutorials": {"x": "text"}},
    {"tutorials": {"x": {"kind": "video", "url": GOOD_VIDEO["url"]}}},                    # no title
    {"tutorials": {"x": {"kind": "podcast", "title": "t"}}},                              # unknown kind
    {"tutorials": {"x": {"kind": "search", "title": "t"}}},                               # no query
    {"tutorials": {"x": {"kind": "search", "title": "t", "query": "q" * 101}}},           # query too long
    {"tutorials": {"x": {**GOOD_SEARCH, "source": 5}}},
])
def test_invalid_files_are_rejected(data):
    with pytest.raises(guides.TutorialError):
        guides.validate(data)


# --- building the link ---------------------------------------------------------------------------

def test_a_video_links_straight_to_the_video():
    link = guides.link("driver_reinstall")
    assert link["url"] == "https://youtu.be/qzpKGFDmd-Y"
    assert link["label"] == "Watch a video" and link["source"] == "Microsoft Support"


def test_a_search_builds_an_encoded_youtube_search_link():
    link = guides.link("flush_dns")
    assert link["url"] == "https://www.youtube.com/results?search_query=ipconfig+%2Fflushdns+Windows+11"
    assert link["label"] == "Find a video on YouTube"


def test_unknown_guide_and_non_step_nodes_have_no_link():
    assert guides.link("nope") is None
    assert guides.for_node(None) is None
    assert guides.for_node({"type": "question", "tutorial": "flush_dns"}) is None
    assert guides.for_node({"type": "step"}) is None


# --- the loader ----------------------------------------------------------------------------------

def _category(**step_extra):
    return {
        "category": "demo", "label": "Demo", "prefix": "z_", "pick_label": "Demo", "keywords": ["demo"],
        "start": "z_s",
        "nodes": {
            "z_s": {"type": "step", "title": "t", "do": "d", "why": "w", "expect": "e",
                    "fixed": "z_ok", "not_fixed": "z_esc", **step_extra},
            "z_ok": {"type": "resolved", "cause": "c", "learn": "l"},
            "z_esc": {"type": "escalate", "reason": "r", "causes": ["x"]},
        },
    }


def test_a_step_with_a_known_guide_is_valid():
    tree.build_knowledge_base([_category(tutorial="flush_dns")])


@pytest.mark.parametrize("value", ["not_a_guide", 5, ["flush_dns"], ""])
def test_a_step_pointing_to_an_unknown_guide_is_refused(value):
    with pytest.raises(tree.TreeError, match="tutorials.json"):
        tree.build_knowledge_base([_category(tutorial=value)])


# --- the real knowledge base ---------------------------------------------------------------------

def _steps():
    return {nid: n for nid, n in tree.TREE.items() if n["type"] == "step"}


def test_the_expected_steps_have_the_expected_guides():
    actual = {nid: n["tutorial"] for nid, n in _steps().items() if n.get("tutorial")}
    assert actual == EXPECTED


def test_physical_cleaning_steps_never_have_a_video():
    steps = _steps()
    for nid in NO_VIDEO:
        assert nid in steps, f"{nid} no longer exists, update NO_VIDEO"
        assert not steps[nid].get("tutorial"), f"{nid} is physical work and must not link to a video"


def test_every_guide_is_used_by_at_least_one_step():
    used = {n["tutorial"] for n in _steps().values() if n.get("tutorial")}
    assert used == set(guides.TUTORIALS)


def test_every_step_that_runs_a_command_has_a_guide():
    for nid, node in _steps().items():
        if node.get("command"):
            assert node.get("tutorial"), f"{nid} runs a command but has no guide"


# --- what the user sees --------------------------------------------------------------------------

def _open_step(client, node_id, category):
    with client.session_transaction() as browser_session:
        browser_session["ts"] = {
            "problem": "test", "category": category, "node": node_id,
            "history": [], "db_id": None, "analysis": None,
        }
    return client.get("/troubleshoot/interview").get_data(as_text=True)


def test_a_step_with_a_video_shows_the_link_and_opens_safely(client):
    html = _open_step(client, "a_driver", "audio")
    assert "Hands-on guide" in html and "Watch a video" in html
    assert 'href="https://youtu.be/qzpKGFDmd-Y"' in html
    assert 'target="_blank"' in html and 'rel="noopener noreferrer"' in html
    assert "stop" in html  # the reminder about videos that open the case


def test_a_step_with_a_search_shows_the_search_link(client):
    html = _open_step(client, "a_service", "audio")
    assert "Find a video on YouTube" in html
    assert "youtube.com/results?search_query=restart+Windows+Audio+service" in html


def test_a_step_without_a_guide_shows_no_guide_block(client):
    assert "Hands-on guide" not in _open_step(client, "a_volume", "audio")


def test_a_physical_step_shows_no_guide_block(client):
    assert "Hands-on guide" not in _open_step(client, "c_port", "battery")
