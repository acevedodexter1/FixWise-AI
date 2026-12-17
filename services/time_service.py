"""Render stored timestamps in the app's local timezone.

Database columns store naive datetimes written with datetime.now() on the app
server. Production containers usually run in UTC, so raw strftime() output shows
UTC to users. Convert those values to APP_TIMEZONE (Asia/Manila by default)
before displaying them.
"""
import os
from datetime import datetime, timedelta, timezone

from flask import current_app, has_app_context

try:
    from zoneinfo import ZoneInfo
except ImportError:  # pragma: no cover - Python without zoneinfo
    ZoneInfo = None

DEFAULT_TIMEZONE = "Asia/Manila"
_FIXED_OFFSETS = {
    "Asia/Manila": 8,
    "Asia/Singapore": 8,
    "Asia/Taipei": 8,
    "Asia/Tokyo": 9,
    "UTC": 0,
    "Etc/UTC": 0,
}


def _display_zone():
    name = ""
    if has_app_context():
        name = current_app.config.get("APP_TIMEZONE") or ""
    name = (name or os.getenv("APP_TIMEZONE") or DEFAULT_TIMEZONE).strip()
    if ZoneInfo is not None:
        try:
            return ZoneInfo(name)
        except Exception:
            pass
    hours = _FIXED_OFFSETS.get(name)
    if hours is not None:
        return timezone(timedelta(hours=hours), name)
    return timezone(timedelta(hours=8), DEFAULT_TIMEZONE)


def to_display(value):
    """Convert a stored datetime to the display timezone, keeping None/empty as-is."""
    if not isinstance(value, datetime):
        return value
    if value.tzinfo is None:
        # Naive values were written in the server's local timezone.
        value = value.astimezone()
    return value.astimezone(_display_zone())


def format_datetime(value, fmt="%b %d, %Y, %I:%M %p"):
    if not value:
        return ""
    return to_display(value).strftime(fmt)


def isoformat_local(value):
    if not value:
        return ""
    return to_display(value).isoformat()


def now_local():
    return datetime.now(_display_zone())
