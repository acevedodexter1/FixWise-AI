"""Normalization: turn the many ways people name a device or a problem into one standard value.

"router", "modem" and "access point" all mean the same device type, and "walang internet"
and "no net" are the same problem. This module holds those mappings so the rest of the app only
ever sees standard values. It is used in two places:
  - to check and fill in what the AI says about the device, and
  - as the keyword fallback when the AI is off, so Filipino and Bisaya wording still works.

It never chooses troubleshooting steps. That stays with the decision trees.
"""
import re

from services import decision_tree_service as tree

UNKNOWN = "unknown"
DEVICE_LABELS = {
    "computer": "Computer",
    "tablet": "Tablet",
    "networking": "Router / network device",
    "electronics": "Electronics / microcontroller",
    "other": "Other",
}
DEVICE_TYPES = tuple(DEVICE_LABELS)

# Below this the app asks the user instead of guessing (see safety_service.apply_confidence).
LOW_CONFIDENCE = 0.5

# Whole-word (or whole-phrase) aliases. When a text names several devices ("my modem cannot
# reach the router") the one mentioned first wins, because it is usually what is broken.
_DEVICE_ALIASES = {
    "tablet": ("tablet", "ipad", "galaxy tab"),
    "computer": (
        "laptop", "notebook", "desktop", "pc", "computer", "kompyuter", "cpu", "windows",
        "macbook", "chromebook", "all-in-one",
    ),
    "networking": (
        "router", "modem", "wifi router", "wi-fi router", "access point", "range extender",
        "wifi extender", "repeater",
    ),
    "electronics": (
        "arduino", "esp32", "esp8266", "raspberry pi", "microcontroller", "breadboard", "servo",
    ),
}
_DEVICE_REGEXES = {
    device: re.compile(r"(?<![\w-])(?:" + "|".join(re.escape(a) for a in aliases) + r")(?![\w])", re.IGNORECASE)
    for device, aliases in _DEVICE_ALIASES.items()
}

# Extra problem words the English keywords in the decision trees do not cover.
# Matched from the start of a word, like tree.detect_category.
_LOCAL_KEYWORDS = {
    "battery": ["baterya", "bateria", "lowbat", "nagcharge", "nagcha-charge", "magcharge", "mag-charge",
                "nauubos", "maubos", "naubos", "hindi nagkakarga", "hindi nag charge", "dili magcharge",
                "dili mag-karga", "battery health"],
    "network": ["walang internet", "wala internet", "walay internet", "walang net", "wala net", "walay net",
                "walang wifi", "walay wifi", "hindi makakonekta", "dili makakonekta", "away sa internet"],
    "audio": ["tunog", "walang tunog", "walay tunog", "walang sound", "walay sound",
              "walang audio", "walay audio", "dungog", "walang sounds", "dili madungog"],
    "display": ["blanko", "blangko", "mitim", "nag-black", "nag-itim", "nag-itom", "itom nga iskrin",
                "itim na screen", "walang display", "walay display", "naka on ang power"],
    "storage": ["napuno", "puno na", "walang space", "wala nang space", "kulang sa space", "walay space"],
    "usb": ["flashdrive", "flashdisk", "flash-drive", "hindi nakikilala", "dili mailhan"],
    "boot": ["asul na screen", "asul nga iskrin", "ayaw mag-on", "ayaw mag on", "ayaw magon", "hindi mag-on",
             "dili mo-on", "dili mag-on", "ayaw mag-boot", "ayaw bumukas", "ayaw magbukas", "hindi bumukas",
             "biglang namatay", "bigla namatay", "namatay habang ginagamit", "nagre-restart", "nag-restart",
             "nagrestart", "mirestart", "mi-restart", "restart ng restart"],
    "performance": ["mabagal", "bagal", "hinay", "naghang", "nagfreeze", "nag-freeze"],
    "overheating": ["sobrang init", "sobra ang init", "mainit na laptop", "nag-iinit", "nag-iinit ang",
                    "sobra nga kainit", "init kaayo", "nag-init", "mainit kaayo"],
}
_MICROPHONE_PATTERN = re.compile(
    r"(?<!\w)(?:microphones?|mics?|mikropono|mikropon)(?!\w)", re.IGNORECASE
)
_MICROPHONE_FAILURE_PHRASES = (
    "not detected", "isn't detected", "is not detected", "not recognized", "isn't recognized",
    "is not recognized", "not showing up", "doesn't show up", "does not show up",
    "not working", "isn't working", "is not working", "doesn't work", "does not work",
    "can't use", "cannot use", "can't detect", "cannot detect", "not picking up",
    "no input", "not recording", "missing", "broken", "hindi gumagana", "di gumagana",
    "dili moandar", "dili mogana", "hindi makita", "dili makita", "hindi ma detect",
    "dili ma detect", "walang microphone", "walang mic", "walay microphone", "walay mic",
)
_USB_DETECTION_TERMS = (
    "not detected", "isn't detected", "is not detected", "not recognized", "isn't recognized",
    "is not recognized", "doesn't show up", "does not show up", "not showing up",
    "doesn't appear", "does not appear", "can't see", "cannot see", "can't find",
    "cannot find", "missing",
)
_SUDDEN_SHUTDOWN_PATTERNS = (
    re.compile(
        r"\bbigla(?:ng)?\b.{0,60}\b(?:namatay|namtay|nmatay|namay|nag[-\s]?off|"
        r"nag[-\s]?shutdown|nag[-\s]?shut\s*down)\b"
    ),
    re.compile(r"\b(?:namatay|namtay|nmatay|namay)\b.{0,40}\b(?:habang ginagamit|while using|during use)\b"),
    re.compile(r"\b(?:suddenly|randomly)\b.{0,40}\b(?:shut(?:ting)?\s+down|turned\s+off|died)\b"),
    re.compile(r"\bkalit\b.{0,60}\b(?:namatay|napatay|nag[-\s]?off|natay)\b"),
)
_POWER_INDICATOR_PATTERN = re.compile(
    r"\b(?:power|pwr)[\s-]*(?:led|light|indicator|indcator|incator)\b"
)
_POWER_BUTTON_PATTERN = re.compile(r"\b(?:power|start)\s+button\b")
_POWER_LIGHT_CHANGE_PATTERN = re.compile(r"\b(?:yellow|orange|amber)\b")


def detect_devices(text):
    """Every standard device type named in free text, in the order they are first mentioned."""
    text = (text or "").replace("_", " ")
    hits = []
    for device, regex in _DEVICE_REGEXES.items():
        match = regex.search(text)
        if match:
            hits.append((match.start(), device))
    return [device for _, device in sorted(hits)]


def detect_device(text):
    """The standard device type named first in free text, or 'unknown'."""
    named = detect_devices(text)
    return named[0] if named else UNKNOWN


def device_hint(text):
    """The device type to suggest to the AI: only when the user's words name exactly one kind."""
    named = detect_devices(text)
    return named[0] if len(named) == 1 else None


def reconcile_device(ai_type, text):
    """Combine the AI's device type with the user's own words. Returns (device_type, overridden).

    The user's words win when they name exactly one kind of device and the AI disagrees
    ("router" is a network device, whatever the AI thinks). When several devices are named, or
    none, the AI's judgement stands, and the words only fill in a gap if the AI said 'unknown'.
    """
    named = detect_devices(text)
    if len(named) == 1 and ai_type != named[0]:
        return named[0], True
    if ai_type == UNKNOWN and named:
        return named[0], False
    return ai_type, False


def normalize_device(value):
    """Map whatever the AI (or a user) wrote for a device to a standard type, or 'unknown'."""
    if not isinstance(value, str):
        return UNKNOWN
    cleaned = value.strip().lower().replace(" ", "_")
    if cleaned in DEVICE_TYPES:
        return cleaned
    return detect_device(value)


def clean_confidence(value):
    """A confidence as a float from 0 to 1, or None if it is missing or not a number.

    Accepts 0.91, "0.91", 91 and "91%" because models are not consistent about it.
    """
    if isinstance(value, bool):
        return None
    if isinstance(value, str):
        text = value.strip().rstrip("%").strip()
        try:
            number = float(text)
        except ValueError:
            return None
        if value.strip().endswith("%"):
            number /= 100
    elif isinstance(value, (int, float)):
        number = float(value)
    else:
        return None
    if number > 1:  # 91 meant 91%
        number /= 100
    if number != number or number < 0 or number > 1:  # NaN or out of range
        return None
    return round(number, 2)


def local_category(text):
    """Category from Filipino/Bisaya problem words, or 'unknown'."""
    text = (text or "").lower()
    scores = {
        cat: sum(1 for k in words if re.search(r"\b" + re.escape(k), text))
        for cat, words in _LOCAL_KEYWORDS.items()
    }
    best = max(scores, key=scores.get)
    return best if scores[best] > 0 else UNKNOWN


def is_power_startup_problem(text):
    """Detect sudden shutdowns followed by an unstable power indicator/button response."""
    text = (text or "").lower()
    sudden_shutdown = any(pattern.search(text) for pattern in _SUDDEN_SHUTDOWN_PATTERNS)
    indicator_change = bool(
        _POWER_INDICATOR_PATTERN.search(text)
        or (_POWER_BUTTON_PATTERN.search(text) and _POWER_LIGHT_CHANGE_PATTERN.search(text))
    )
    return sudden_shutdown and indicator_change


def detect_category(text):
    """Choose a known category, preferring explicit Filipino/Bisaya symptom phrases."""
    if is_power_startup_problem(text):
        return "boot"
    local = local_category(text)
    if local != UNKNOWN:
        return local
    category = tree.detect_category(text)
    return category


def is_microphone_problem(text):
    """Distinguish microphone input failures from speaker/output audio problems."""
    value = (text or "").lower()
    microphone = _MICROPHONE_PATTERN.search(value)
    if not microphone:
        return False
    for phrase in _MICROPHONE_FAILURE_PHRASES:
        match = re.search(r"\b" + re.escape(phrase) + r"\b", value)
        if match and abs(match.start() - microphone.start()) <= 80:
            return True
    return False


def is_usb_detection_problem(text):
    """Whether the user explicitly describes a USB device that Windows cannot see."""
    text = (text or "").lower()
    names_usb_device = re.search(r"\b(?:usb|flash[\s-]?drive|flash disk|pen drive|thumb drive)\b", text)
    cannot_detect = any(re.search(r"\b" + re.escape(term), text) for term in _USB_DETECTION_TERMS)
    return bool(names_usb_device and cannot_detect)
