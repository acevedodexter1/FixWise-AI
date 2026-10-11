"""Cited sources: validation rules and the boot-tree citations. Pure Python, no database needed.

Run from the project root:  pytest tests/test_sources.py
"""
import copy
from datetime import date

import pytest

from services import decision_tree_service as tree
from services import source_service

GOOD = {
    "sources": {
        "a": {
            "title": "T", "publisher": "Microsoft Support",
            "url": "https://support.microsoft.com/en-us/windows/x", "last_reviewed": "2026-10-11",
        }
    }
}


def _bad(**changes):
    data = copy.deepcopy(GOOD)
    data["sources"]["a"].update(changes)
    return data


def test_real_sources_file_is_valid():
    assert source_service.SOURCES  # loaded and validated at import time


@pytest.mark.parametrize("changes", [
    {"url": "http://support.microsoft.com/x"},          # not https
    {"url": "https://evil.example.com/x"},              # not a trusted host
    {"url": "https://support.microsoft.com.evil.com/x"},  # look-alike host
    {"url": "javascript:alert(1)"},
    {"last_reviewed": "yesterday"},
    {"last_reviewed": ""},
    {"title": ""},
    {"publisher": "x" * 61},
])
def test_invalid_source_is_refused(changes):
    with pytest.raises(source_service.SourceError):
        source_service.validate(_bad(**changes))


def test_valid_source_is_accepted():
    assert "a" in source_service.validate(copy.deepcopy(GOOD))


def test_unknown_source_id_in_a_step_is_refused():
    node = {"type": "step", "sources": ["does_not_exist"]}
    with pytest.raises(tree.TreeError):
        tree._validate_sources("s", node)


def test_only_steps_may_cite_sources():
    nodes = {"r": {"type": "resolved", "cause": "c", "learn": "l", "sources": ["ms_startup_repair"]}}
    with pytest.raises(tree.TreeError):
        tree._validate_nodes(nodes)


def test_boot_recovery_steps_cite_a_microsoft_page():
    for node_id in ("w_recovery", "w_repair", "w_update", "w_restore"):
        cited = source_service.for_node(tree.get_node(node_id))
        assert cited and all(s["url"].startswith("https://support.microsoft.com/") for s in cited), node_id


def test_steps_without_a_verified_source_show_none():
    assert source_service.for_node(tree.get_node("w_unplug")) == []
    assert source_service.for_node(tree.get_node("w_start")) == []  # a question, never cited


def test_stale_flag_after_a_year():
    node = {"type": "step", "sources": ["ms_startup_repair"]}
    assert source_service.for_node(node, today=date(2026, 10, 12))[0]["stale"] is False
    assert source_service.for_node(node, today=date(2028, 1, 1))[0]["stale"] is True


def test_network_steps_cite_official_pages_and_adapter_step_stays_uncited():
    for node_id in ("n_toggle", "n_router", "n_dns"):
        cited = source_service.for_node(tree.get_node(node_id))
        assert cited, node_id
        assert all(s["url"].startswith(("https://support.microsoft.com/", "https://learn.microsoft.com/")) for s in cited)
    # no official Microsoft page was found for disabling/enabling the adapter, so it must not cite one
    assert source_service.for_node(tree.get_node("n_adapter")) == []
