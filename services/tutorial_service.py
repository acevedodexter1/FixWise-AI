"""Hands-on guides: a link to a YouTube video for the harder steps.

The guides live in knowledge/tutorials.json, not inside the steps, so one video can serve many
steps and a link can be replaced in one place. A step points to a guide with "tutorial": "<id>".

Two kinds of guide:
  video  : a specific YouTube video that someone has actually watched and checked.
  search : opens a YouTube search for the technique. It can never go dead and nothing is made up,
           which makes it the honest default until a good video has been picked.

Everything is checked when the app starts. Only plain YouTube links are accepted, and the page
only ever links out (no embedded player), so a bad entry cannot run anything inside the app.
"""
import json
import re
from pathlib import Path
from urllib.parse import quote_plus

TUTORIAL_FILE = Path(__file__).resolve().parent.parent / "knowledge" / "tutorials.json"
KINDS = ("video", "search")
SEARCH_URL = "https://www.youtube.com/results?search_query="
_VIDEO_URL = re.compile(
    r"^https://(?:www\.youtube\.com/watch\?v=|youtu\.be/)[A-Za-z0-9_-]{11}(?:[?&][A-Za-z0-9_=.%-]+)*$"
)


class TutorialError(ValueError):
    """The tutorials file is invalid."""


def validate(data):
    """Check the loaded file and return the {id: guide} dictionary."""
    guides = data.get("tutorials") if isinstance(data, dict) else None
    if not isinstance(guides, dict) or not guides:
        raise TutorialError("tutorials.json needs a non-empty 'tutorials' object")
    for guide_id, guide in guides.items():
        if not isinstance(guide, dict):
            raise TutorialError(f"{guide_id}: must be an object")
        title = guide.get("title")
        if not isinstance(title, str) or not title.strip() or len(title) > 120:
            raise TutorialError(f"{guide_id}: needs a 'title' of up to 120 characters")
        kind = guide.get("kind")
        if kind not in KINDS:
            raise TutorialError(f"{guide_id}: kind must be one of {', '.join(KINDS)}, not {kind!r}")
        if kind == "video":
            url = guide.get("url")
            if not isinstance(url, str) or not _VIDEO_URL.match(url):
                raise TutorialError(
                    f"{guide_id}: a video needs a YouTube link like https://www.youtube.com/watch?v=XXXXXXXXXXX "
                    "or https://youtu.be/XXXXXXXXXXX"
                )
        else:
            query = guide.get("query")
            if not isinstance(query, str) or not query.strip() or len(query) > 100:
                raise TutorialError(f"{guide_id}: a search needs a 'query' of up to 100 characters")
        source = guide.get("source")
        if source is not None and (not isinstance(source, str) or len(source) > 60):
            raise TutorialError(f"{guide_id}: 'source' must be short text")
    return guides


def load(path=None):
    path = TUTORIAL_FILE if path is None else path
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise TutorialError(f"cannot read {path}: {error}") from error
    return validate(data)


TUTORIALS = load()


def reload():
    """Reload hands-on guides after an admin edit. Raises TutorialError if invalid."""
    global TUTORIALS
    TUTORIALS = load()


def link(guide_id):
    """What the page needs to show one guide, or None if the id is unknown."""
    guide = TUTORIALS.get(guide_id)
    if guide is None:
        return None
    if guide["kind"] == "video":
        url, label = guide["url"], "Watch a video"
    else:
        url, label = SEARCH_URL + quote_plus(guide["query"]), "Find a video on YouTube"
    return {
        "id": guide_id,
        "kind": guide["kind"],
        "title": guide["title"],
        "source": guide.get("source", ""),
        "url": url,
        "label": label,
    }


def for_node(node):
    """The guide for a step node, or None."""
    if not node or node.get("type") != "step" or not node.get("tutorial"):
        return None
    return link(node["tutorial"])
