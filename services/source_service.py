"""Cited sources: where a troubleshooting step's guidance comes from.

Sources live in knowledge/sources.json, not inside the steps, so one page can back many steps and a
link or review date is fixed in one place. A step points to its sources with "sources": ["<id>"].

Rules, all checked when the app starts (a bad entry fails fast, like tutorials.json):
  * https links only, and only on TRUSTED_HOSTS. Adding a new publisher is a deliberate code change.
  * every source has a title, publisher and a last_reviewed date (YYYY-MM-DD).
  * the page only ever links out; nothing from the source is fetched or run by the app.

last_reviewed means a person opened the page and confirmed it supports the step on that date.
"""
import json
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

from services import brand_service

SOURCE_FILE = Path(__file__).resolve().parent.parent / "knowledge" / "sources.json"
TRUSTED_HOSTS = tuple(sorted(brand_service.hosts()))
STALE_AFTER_DAYS = 365  # older than this: the page tells the reader to double-check


class SourceError(ValueError):
    """The sources file is invalid."""


def _text(source_id, source, field, limit, required=True):
    value = source.get(field)
    if value is None and not required:
        return
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise SourceError(f"{source_id}: needs a '{field}' of up to {limit} characters")


def validate(data):
    """Check the loaded file and return the {id: source} dictionary."""
    sources = data.get("sources") if isinstance(data, dict) else None
    if not isinstance(sources, dict) or not sources:
        raise SourceError("sources.json needs a non-empty 'sources' object")
    for source_id, source in sources.items():
        if not isinstance(source, dict):
            raise SourceError(f"{source_id}: must be an object")
        _text(source_id, source, "title", 150)
        _text(source_id, source, "publisher", 60)
        _text(source_id, source, "applies_to", 60, required=False)
        url = source.get("url")
        parsed = urlparse(url) if isinstance(url, str) else None
        if not parsed or parsed.scheme != "https" or parsed.hostname not in TRUSTED_HOSTS:
            raise SourceError(
                f"{source_id}: 'url' must be an https link on one of: {', '.join(TRUSTED_HOSTS)}"
            )
        try:
            date.fromisoformat(source.get("last_reviewed", ""))
        except (TypeError, ValueError):
            raise SourceError(f"{source_id}: 'last_reviewed' must be a date like 2026-10-11") from None
        scopes = source.get("brands", [brand_service.GENERAL])
        if not isinstance(scopes, list) or not scopes or not all(
            isinstance(item, str) and brand_service.is_known(item) for item in scopes
        ):
            raise SourceError(f"{source_id}: 'brands' must be a non-empty list of known brand keys")
    return sources


def load(path=None):
    path = SOURCE_FILE if path is None else path
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise SourceError(f"cannot read {path}: {error}") from error
    return validate(data)


SOURCES = load()


def reload():
    """Reload reviewed sources after an admin edit. Raises SourceError if invalid."""
    global SOURCES
    SOURCES = load()


def link(source_id, today=None):
    """What the page needs to show one source, or None if the id is unknown."""
    source = SOURCES.get(source_id)
    if source is None:
        return None
    reviewed = date.fromisoformat(source["last_reviewed"])
    age = ((today or date.today()) - reviewed).days
    return {
        "id": source_id,
        "title": source["title"],
        "publisher": source["publisher"],
        "applies_to": source.get("applies_to", ""),
        "url": source["url"],
        "last_reviewed": source["last_reviewed"],
        "brands": list(source.get("brands", [brand_service.GENERAL])),
        "stale": age > STALE_AFTER_DAYS,
    }


def for_node(node, today=None, brand=None):
    """Cited sources for a step, limited to general plus the selected brand."""
    if not node or node.get("type") != "step":
        return []
    allowed = brand_service.allowed(brand)
    return [
        item for item in (link(i, today) for i in node.get("sources", []))
        if item and allowed.intersection(item["brands"])
    ]
