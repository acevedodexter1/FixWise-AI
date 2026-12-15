"""References for a troubleshooting run: one per step, plus a list for the session.

Only official, curated sources are shown. A step without a reviewed citation is not
given a made-up one: it can show a clearly labelled *related* official document for
background, or say plainly that no verified reference is attached yet.
"""
import logging

from services import brand_service, decision_tree_service as tree
from services import retrieval_service, source_service

MAX_SESSION_REFERENCES = 8
_STEP_FIELDS = ("title", "do", "why", "expect")


def _display(record, kind):
    return {
        "id": record.get("id", ""),
        "title": record.get("title", ""),
        "publisher": record.get("publisher", ""),
        "url": record.get("url", ""),
        "applies_to": record.get("applies_to", ""),
        "last_reviewed": record.get("last_reviewed") or record.get("checked_on") or "",
        "stale": bool(record.get("stale", False)),
        "kind": kind,
    }


def for_node(node, brand=None, category=None):
    """Citations for the step on screen, scoped to general + the selected brand."""
    if not node or node.get("type") != "step":
        return []
    cited = source_service.for_node(node, brand=brand)
    if cited:
        return [_display(item, "step") for item in cited]

    # No reviewed citation on this step. Offer a clearly labelled related document
    # rather than pretending a generic page is the source of the step.
    query = " ".join(str(node.get(field, "")).strip() for field in _STEP_FIELDS if node.get(field))
    if not query:
        return []
    try:
        related = retrieval_service.retrieve(
            query, category_hint=category, category_filter=category, brand=brand, limit=1,
        )
    except Exception:
        logging.getLogger(__name__).exception("Could not find a related reference for a step")
        return []
    return [_display(item, "related") for item in related]


def _node_from_entry(entry, category=None):
    """Find the decision-tree node behind a history entry, for older saved sessions.

    New entries carry their node id. Older database rows only store the prompt, so
    fall back to an exact text match and ignore an ambiguous one instead of guessing.
    """
    node_id = (entry or {}).get("node_id")
    if node_id in tree.TREE:
        return tree.TREE[node_id]
    text = str((entry or {}).get("text", "")).strip()
    if not text:
        return None
    matches = []
    for candidate_id, candidate in tree.TREE.items():
        if candidate.get("type") not in ("question", "step"):
            continue
        label = candidate["text"] if candidate["type"] == "question" else candidate.get("title", "")
        if str(label).strip() != text:
            continue
        node_category = tree.category_of(candidate_id)
        if category and node_category and node_category != category:
            continue
        matches.append(candidate)
    return matches[0] if len(matches) == 1 else None


def for_session(ts, brand=None, category=None, current_node=None):
    """Every distinct official reference used by this run, in the order it was used."""
    if not isinstance(ts, dict):
        return []
    refs, seen_urls = [], set()
    allowed = brand_service.allowed(brand)

    def add(record, kind):
        if not isinstance(record, dict):
            return
        scopes = record.get("brands")
        scopes = scopes if isinstance(scopes, (list, tuple, set)) else [brand_service.GENERAL]
        url = record.get("url", "")
        if not url or url in seen_urls or len(refs) >= MAX_SESSION_REFERENCES:
            return
        if not allowed.intersection(scopes):  # never leak another brand's document
            return
        seen_urls.add(url)
        refs.append(_display(record, kind))

    analysis = ts.get("analysis") or {}
    for item in analysis.get("evidence_sources") or []:
        add(item, "summary")

    nodes = []
    for entry in ts.get("history") or []:
        node = _node_from_entry(entry, category)
        if node is not None:
            nodes.append(node)
    if current_node and current_node.get("type") == "step":
        nodes.append(current_node)
    for node in nodes:
        if node.get("type") != "step":
            continue
        for item in for_node(node, brand=brand, category=category):
            add(item, item.get("kind", "step"))
    return refs
