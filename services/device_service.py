"""Device profiles: saving a user's computers and attaching one to a troubleshooting session."""
import json
from datetime import datetime

from flask import current_app

from extensions import db
from models import Device, SessionDevice

DEVICE_TYPES = ("Laptop", "Desktop", "All-in-one", "Other")
OPERATING_SYSTEMS = ("Windows 11", "Windows 10", "Windows 8.1 or older", "macOS", "Linux", "Other")
DEVICE_KIND_LABELS = {
    "laptop": "Laptop",
    "desktop": "Desktop",
    "all-in-one": "All-in-one",
    "other": "Other",
    "router": "Router / Wi-Fi",
}
_TYPE_BY_KEY = {
    "laptop": "Laptop",
    "desktop": "Desktop",
    "all-in-one": "All-in-one",
    "other": "Other",
}
_KEY_BY_TYPE = {value: key for key, value in _TYPE_BY_KEY.items()}
_GENERIC_BRANDS = {"general", "other", "other / not sure", "not sure", "unknown", "other brand"}
_GENERIC_MODELS = {"", "not provided", "unknown", "n/a"}
MAX_DEVICES = 10


def _clean(value, limit):
    return " ".join(str(value or "").strip().split())[:limit]


def normalize_type(value):
    """Map a device kind/type value to a stored Device.device_type, or None."""
    text = _clean(value, 40).lower()
    if not text:
        return None
    if text in _TYPE_BY_KEY:
        return _TYPE_BY_KEY[text]
    for item in DEVICE_TYPES:
        if text == item.lower():
            return item
    if text in ("all in one", "allinone", "aio"):
        return "All-in-one"
    if text in ("pc", "computer", "laptop pc", "desktop pc"):
        return "Desktop" if "desktop" in text else "Laptop"
    return None


def kind_for_type(value):
    return _KEY_BY_TYPE.get(normalize_type(value), "")


def clean_brand(value):
    """Keep a custom brand, but treat placeholder choices as no brand."""
    text = _clean(value, 60)
    return "" if text.lower() in _GENERIC_BRANDS else text


def clean_model(value, limit=80):
    text = _clean(value, limit)
    return "" if text.lower() in _GENERIC_MODELS else text


def is_meaningful_selection(device_kind="", brand="", model=""):
    if normalize_type(device_kind):
        return True
    if clean_brand(brand):
        return True
    return bool(clean_model(model))


def list_for(user_id):
    return (
        Device.query.filter_by(user_id=user_id)
        .order_by(Device.is_default.desc(), Device.use_count.desc(), Device.name.asc())
        .all()
    )


def get_owned(device_id, user_id):
    """The device, only if it belongs to this user. Anything else is None."""
    device = db.session.get(Device, device_id)
    return device if device is not None and device.user_id == user_id else None


def serialize(device):
    """Client-safe device data for the conversation workspace picker."""
    return {
        "id": device.id,
        "name": device.name or "",
        "deviceType": device.device_type or "Other",
        "typeKey": kind_for_type(device.device_type) or "other",
        "brand": device.brand or "",
        "model": device.model or "",
        "os": device.os or "",
        "notes": device.notes or "",
        "isDefault": bool(device.is_default),
        "useCount": int(device.use_count or 0),
        "lastUsedAt": device.last_used_at.isoformat() if device.last_used_at else "",
        "source": device.source or "manual",
    }


def find_duplicate(user_id, device_type, brand, model):
    """Find the same user's device by type/brand/model, ignoring case and spacing."""
    wanted_type = (normalize_type(device_type) or "Other").lower()
    wanted_brand = clean_brand(brand).lower()
    wanted_model = clean_model(model).lower()
    for device in Device.query.filter_by(user_id=user_id).all():
        if (
            (normalize_type(device.device_type) or "Other").lower() == wanted_type
            and clean_brand(device.brand).lower() == wanted_brand
            and clean_model(device.model).lower() == wanted_model
        ):
            return device
    return None


def record_used(device, commit=True):
    """Update usage metadata for a device used in troubleshooting."""
    if device is None:
        return None
    device.use_count = int(device.use_count or 0) + 1
    device.last_used_at = datetime.now()
    if commit:
        try:
            db.session.commit()
        except Exception:
            db.session.rollback()
            current_app.logger.exception("Could not update device usage")
    return device


def touch(device):
    """Alias used when a saved device is selected for a session."""
    return record_used(device)


def auto_save(
    user_id,
    device_type="",
    brand="",
    model="",
    os_name="",
    notes="",
    name="",
    source="conversation",
):
    """Create or reuse a device profile for a signed-in user's troubleshooting session.

    Repeated selections of the same type/brand/model reuse one row and bump its
    last-used details instead of creating duplicates. The 10-device cap still
    applies; when full, the session keeps its snapshot without a new profile.
    """
    if not user_id:
        return None
    normalized_type = normalize_type(device_type) or "Other"
    clean_brand_value = clean_brand(brand)
    clean_model_value = clean_model(model)
    existing = find_duplicate(user_id, normalized_type, clean_brand_value, clean_model_value)
    if existing is not None:
        return record_used(existing)
    if Device.query.filter_by(user_id=user_id).count() >= MAX_DEVICES:
        return None
    fallback_name = " ".join(part for part in (clean_brand_value, clean_model_value) if part)
    if not fallback_name:
        fallback_name = f"{normalized_type} device"
    device_name = (_clean(name, 80) or fallback_name)[:80]
    has_default = Device.query.filter_by(user_id=user_id, is_default=True).first() is not None
    device = Device(
        user_id=user_id,
        name=device_name,
        device_type=normalized_type,
        brand=clean_brand_value or None,
        model=clean_model_value or None,
        os=_clean(os_name, 30) or None,
        notes=_clean(notes, 300) or None,
        source="conversation" if source == "conversation" else "manual",
        is_default=not has_default,
        use_count=1,
        last_used_at=datetime.now(),
    )
    try:
        db.session.add(device)
        db.session.commit()
        return device
    except Exception:
        db.session.rollback()
        current_app.logger.exception("Could not auto-save the conversation device")
        return None


def make_default(device):
    """Make one device the user's default, clearing the old default."""
    if device is None:
        return None
    try:
        Device.query.filter(
            Device.user_id == device.user_id,
            Device.id != device.id,
        ).update({"is_default": False}, synchronize_session=False)
        device.is_default = True
        db.session.commit()
        return device
    except Exception:
        db.session.rollback()
        current_app.logger.exception("Could not set the default device")
        return None


def summary(snapshot):
    """One readable line, e.g. 'School laptop: Laptop, Acer Aspire 5, Windows 11'."""
    if not snapshot:
        return ""
    details = [
        snapshot.get("type"),
        " ".join(part for part in (snapshot.get("brand"), snapshot.get("model")) if part),
        snapshot.get("os"),
    ]
    details = ", ".join(part for part in details if part)
    name = snapshot.get("name") or ""
    return f"{name}: {details}" if name and details else name or details


def attach(session_id, device):
    """Link a device to a session by copying its facts. Never raises: a failure must not stop troubleshooting."""
    try:
        db.session.add(SessionDevice(
            session_id=session_id, device_id=device.id, snapshot=json.dumps(device.snapshot()),
        ))
        db.session.commit()
    except Exception:
        db.session.rollback()
        current_app.logger.exception("Could not attach the device to the session")


def attach_snapshot(session_id, snapshot, commit=True):
    """Save device details supplied for this troubleshooting run without creating a profile.

    Pass commit=False when the caller is committing a larger transaction itself; in that
    case failures are re-raised so the caller can roll back instead of leaving a half-saved
    session.
    """
    try:
        db.session.add(SessionDevice(
            session_id=session_id,
            device_id=None,
            snapshot=json.dumps({
                "name": snapshot.get("name", ""),
                "type": snapshot.get("type", ""),
                "brand": snapshot.get("brand", ""),
                "model": snapshot.get("model", ""),
                "os": snapshot.get("os", ""),
                "notes": snapshot.get("notes", ""),
            }),
        ))
        if commit:
            db.session.commit()
    except Exception:
        if commit:
            db.session.rollback()
            current_app.logger.exception("Could not save the device details for this session")
            return
        raise


def snapshot_for(session_id):
    """The device facts saved with a session, or None if no device was chosen."""
    if not session_id:
        return None
    row = SessionDevice.query.filter_by(session_id=session_id).first()
    if row is None:
        return None
    try:
        return json.loads(row.snapshot)
    except ValueError:
        return None
