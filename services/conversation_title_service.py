"""Create concise, stable titles for saved troubleshooting conversations."""
import re

from services import decision_tree_service as tree

MAX_TITLE_LENGTH = 80
_GENERIC_TITLES = {"hi", "hello", "hey", "new chat", "conversation", "chat", "help"}
_OPENING_GREETING = re.compile(r"^(?:hi|hello|hey)\b[\s,!.:-]*", re.IGNORECASE)


def _fallback(category):
    label = tree.CATEGORY_LABELS.get(category, "")
    if label and category != "unknown":
        return f"{label} help"
    return "Computer help request"


def generate_title(problem, category="unknown"):
    """Use the initial report as a readable title without replacing its source text."""
    title = re.sub(r"\s+", " ", (problem or "")).strip()
    title = _OPENING_GREETING.sub("", title).strip()
    normalized = re.sub(r"[\W_]+", " ", title.casefold()).strip()
    if not title or normalized in _GENERIC_TITLES:
        return _fallback(category)
    if len(title) > MAX_TITLE_LENGTH:
        clipped = title[: MAX_TITLE_LENGTH - 3]
        title = clipped.rsplit(" ", 1)[0].rstrip(" .,:;") + "..."
    return title


def display_title(saved_title, problem, category="unknown"):
    """Honor a manually saved title; otherwise provide a generated fallback."""
    if isinstance(saved_title, str) and saved_title.strip():
        return saved_title.strip()
    return generate_title(problem, category)
