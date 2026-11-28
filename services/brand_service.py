"""Brand registry: turn the device the user selected into an evidence scope.

A troubleshooting run is always allowed to use 'general' guidance. When the user
selects a known brand, that brand's own curated documents are added and every
other brand's documents are excluded. The registry also owns the list of
official hosts that evidence and citation files may link to.
"""
import json
import re
from pathlib import Path

BRANDS_FILE = Path(__file__).resolve().parent.parent / "knowledge" / "brands.json"
GENERAL = "general"


class BrandError(ValueError):
    """The brand registry is malformed."""


def load(path=BRANDS_FILE):
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise BrandError(f"cannot read {path}: {error}") from error
    brands = data.get("brands") if isinstance(data, dict) else None
    if not isinstance(brands, dict) or GENERAL not in brands:
        raise BrandError("brands.json needs a 'brands' object with a 'general' entry")
    for key, config in brands.items():
        if not isinstance(config, dict):
            raise BrandError(f"{key}: must be an object")
        label = config.get("label")
        if not isinstance(label, str) or not label.strip():
            raise BrandError(f"{key}: needs a non-empty 'label'")
        for field in ("aliases", "hosts", "image_hosts"):
            values = config.get(field, [])
            if not isinstance(values, list) or not all(isinstance(v, str) and v.strip() for v in values):
                raise BrandError(f"{key}: '{field}' must be a list of non-empty strings")
        devices = config.get("devices", ["computer"])
        if (not isinstance(devices, list) or not devices
                or not all(isinstance(v, str) and v.strip() for v in devices)):
            raise BrandError(f"{key}: 'devices' must be a non-empty list of device types")
        models = config.get("models", [])
        if not isinstance(models, list) or not all(isinstance(m, str) and m.strip() for m in models):
            raise BrandError(f"{key}: 'models' must be a list of non-empty strings")
        if any(" " in host or "." not in host for host in config["hosts"] + config.get("image_hosts", [])):
            raise BrandError(f"{key}: hosts must be hostnames, not URLs")
    return brands


BRANDS = load()
HOSTS = frozenset(host for config in BRANDS.values() for host in config["hosts"])
IMAGE_HOSTS = frozenset(
    host for config in BRANDS.values() for host in config["hosts"] + config.get("image_hosts", [])
)


def choices(device_type="computer"):
    """[(key, label)] for a device's brand dropdown; 'other' comes first.

    Computer is the default because the evidence corpus and tests use that list.
    Passing ``networking`` returns router brands only, so a router card never
    offers laptop brands such as HP or Lenovo.
    """
    ordered = [GENERAL] + sorted(
        key for key, config in BRANDS.items()
        if key != GENERAL and device_type in config.get("devices", ["computer"])
    )
    return [(key, BRANDS[key]["label"]) for key in ordered if key in BRANDS]


def models_for(device_type="computer"):
    """Short, typed-model suggestions for the selected device type."""
    return {
        key: list(config["models"])
        for key, config in BRANDS.items()
        if key != GENERAL and device_type in config.get("devices", ["computer"]) and config.get("models")
    }


def label(key):
    return BRANDS.get(key, BRANDS[GENERAL])["label"]


def normalize(value, device_type=None):
    """Map a submitted brand word to a registry key, or None if unknown.

    When ``device_type`` is given, brands for another device are ignored, so a
    laptop model cannot silently become the router's brand.
    """
    text = re.sub(r"\s+", " ", str(value or "").strip().lower())
    if not text:
        return None
    for key, config in BRANDS.items():
        if device_type and device_type not in config.get("devices", ["computer"]):
            continue
        for alias in [key] + config.get("aliases", []):
            if len(alias) < 2:
                continue
            pattern = r"(?<![a-z0-9])" + re.escape(alias) + r"(?![a-z0-9])"
            if re.search(pattern, text):
                return GENERAL if key == GENERAL else key
    return None


def allowed(value):
    """The dataset scopes a session may search: general, plus a known selected brand."""
    key = normalize(value)
    if not key or key == GENERAL:
        return frozenset({GENERAL})
    return frozenset({GENERAL, key})


def scope_label(value):
    key = normalize(value)
    return "General guidance only" if not key or key == GENERAL else f"General + {label(key)}"


def hosts():
    return HOSTS


def image_hosts():
    """Official domains allowed as product-photo source pages (not evidence)."""
    return IMAGE_HOSTS


def is_known(key):
    return isinstance(key, str) and key in BRANDS
