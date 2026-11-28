"""Curated popular-model picker.

Each entry keeps a locally cached copy of an official manufacturer product photo
for fast, reliable loading. ``source`` is the official page the photo came from;
only official hosts from ``brands.json`` are accepted. Free-text model entry stays
available for exact configurations that are not in this short list.
"""
import json
import re
from pathlib import Path
from urllib.parse import urlparse

from services import brand_service

CATALOG_FILE = Path(__file__).resolve().parent.parent / "knowledge" / "model_catalog.json"
IMAGE_DIR = "images/models"
_SAFE_NAME = re.compile(r"^[a-z0-9][a-z0-9_-]*\.(png|jpe?g|webp|svg)$", re.IGNORECASE)


class CatalogError(ValueError):
    """The model catalog is malformed."""


def _check_image(value, where):
    """Local, safe static paths only; remote hotlinks would break or leak trackers."""
    text = str(value or "").strip().replace("\\", "/")
    prefix = IMAGE_DIR + "/"
    if not text.startswith(prefix):
        raise CatalogError(f"{where}: image must live under static/{IMAGE_DIR}")
    name = text[len(prefix):]
    if "/" in name or not _SAFE_NAME.fullmatch(name):
        raise CatalogError(f"{where}: unsafe image filename {value!r}")
    return text


def _check_source(value, where):
    parsed = urlparse(str(value or "").strip())
    if parsed.scheme != "https" or not parsed.netloc or parsed.username or parsed.password:
        raise CatalogError(f"{where}: source must be an https page")
    if parsed.hostname not in brand_service.image_hosts():
        raise CatalogError(f"{where}: source host {parsed.hostname!r} is not an official brand host")
    return value.strip()


def load(path=CATALOG_FILE):
    """Return ``{brand_key: [model, ...]}``; an absent catalog simply disables the picker."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except (OSError, ValueError) as error:
        raise CatalogError(f"cannot read {path}: {error}") from error

    groups = data.get("models") if isinstance(data, dict) else None
    if not isinstance(groups, dict):
        raise CatalogError("model_catalog.json needs a 'models' object")
    result = {}
    seen_images, seen_ids = set(), set()
    for brand, entries in groups.items():
        if not brand_service.is_known(brand) or brand == brand_service.GENERAL:
            raise CatalogError(f"{brand}: unknown brand key")
        if not isinstance(entries, list):
            raise CatalogError(f"{brand}: models must be a list")
        cleaned = []
        for index, entry in enumerate(entries):
            where = f"{brand}[{index}]"
            if not isinstance(entry, dict):
                raise CatalogError(f"{where}: must be an object")
            model_id = str(entry.get("id", "")).strip()
            label = str(entry.get("label", "")).strip()
            if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", model_id):
                raise CatalogError(f"{where}: invalid id {model_id!r}")
            if not label or len(label) > 80:
                raise CatalogError(f"{where}: label must be 1-80 characters")
            if model_id in seen_ids:
                raise CatalogError(f"{where}: duplicate id {model_id!r}")
            seen_ids.add(model_id)
            image = _check_image(entry.get("image"), where)
            if image in seen_images:
                raise CatalogError(f"{where}: duplicate image {image!r}")
            seen_images.add(image)
            source = _check_source(entry.get("source"), where)
            family = str(entry.get("family") or "Popular models").strip()[:40]
            cleaned.append({
                "id": model_id,
                "label": label,
                "family": family,
                "image": image,
                "source": source,
                "source_label": str(entry.get("source_label") or "Official source").strip()[:60],
            })
        result[brand] = cleaned
    return result


def by_brand():
    """Catalog entries in the same order as the brand dropdown."""
    grouped = load()
    return [(key, grouped[key]) for key, _ in brand_service.choices() if grouped.get(key)]


def count():
    return sum(len(models) for _, models in by_brand())


def context():
    """Template variables for the reusable visual model picker."""
    picker = by_brand()
    return {
        "model_picker": picker,
        "model_count": sum(len(models) for _, models in picker),
        "brand_labels": dict(brand_service.choices()),
    }
