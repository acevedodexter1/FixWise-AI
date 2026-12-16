"""Attachment validation and storage for conversation composer images.

Images are validated from their real bytes (never the file name), capped in
number and size, and stored only with the signed-in owner's session.
"""
import os

from flask import current_app
from sqlalchemy.exc import SQLAlchemyError

from extensions import db
from models import SessionAttachment
from services import screenshot_service

MAX_ATTACHMENTS = 3
MAX_ATTACHMENT_BYTES = 4 * 1024 * 1024
MAX_TOTAL_BYTES = 4_500_000  # keep the whole multipart request under the 5 MB app limit
ALLOWED_MIME = {"image/png", "image/jpeg", "image/webp"}
_EXTENSIONS = {"image/png": ".png", "image/jpeg": ".jpg", "image/webp": ".webp"}


class AttachmentError(ValueError):
    """A user-facing attachment validation message."""


def _safe_name(filename, mime):
    original = os.path.basename(str(filename or "").replace("\\", "/")).strip()
    stem, ext = os.path.splitext(original)
    cleaned = "".join(char for char in stem if char.isalnum() or char in "._- ").strip(" .-_")
    cleaned = cleaned[:80] or "image"
    extension = ext.lower() if ext.lower() in (".png", ".jpg", ".jpeg", ".webp") else _EXTENSIONS[mime]
    return (cleaned + extension)[:120]


def collect(files):
    """Validate uploaded images.

    Returns ``(items, error)`` where each item has filename, mime_type, size and
    data. Empty file inputs (no filename) are ignored.
    """
    items = []
    total = 0
    uploads = [upload for upload in (files or []) if upload and upload.filename]
    if not uploads:
        return items, None
    if len(uploads) > MAX_ATTACHMENTS:
        return None, f"You can attach up to {MAX_ATTACHMENTS} images per message."

    for upload in uploads:
        data = upload.read()
        if not data:
            return None, "That image is empty. Choose another image and try again."
        if len(data) > MAX_ATTACHMENT_BYTES:
            return None, "Each image must be 4 MB or smaller."
        total += len(data)
        if total > MAX_TOTAL_BYTES:
            return None, "Attached images are too large together. Choose smaller images."
        mime = screenshot_service.sniff_image(data)
        if mime not in ALLOWED_MIME:
            return None, "Attach PNG, JPG or WebP images only."
        items.append({
            "filename": _safe_name(upload.filename, mime),
            "mime_type": mime,
            "size": len(data),
            "data": data,
        })
    return items, None


def save_for_session(session_id, items, commit=True):
    """Store validated images for a session. Never raises when commit=True."""
    if not session_id or not items:
        return False
    try:
        for item in items:
            db.session.add(SessionAttachment(
                session_id=session_id,
                filename=item["filename"],
                mime_type=item["mime_type"],
                size=item["size"],
                data=item["data"],
            ))
        if commit:
            db.session.commit()
        return True
    except SQLAlchemyError:
        if commit:
            db.session.rollback()
        current_app.logger.exception("Could not save session attachments")
        return False


def metadata_for(session_id):
    if not session_id:
        return []
    return (
        SessionAttachment.query
        .filter_by(session_id=session_id)
        .order_by(SessionAttachment.id)
        .with_entities(
            SessionAttachment.id,
            SessionAttachment.session_id,
            SessionAttachment.filename,
            SessionAttachment.mime_type,
            SessionAttachment.size,
        )
        .all()
    )


def serialized_for_session(session_id):
    """JSON-safe attachment metadata for the interview session state and pages."""
    return [
        {
            "id": row.id,
            "filename": row.filename,
            "mime_type": row.mime_type,
            "size": int(row.size or 0),
        }
        for row in metadata_for(session_id)
    ]


def get_for_session_user(attachment_id, user_id):
    """An attachment only if its session belongs to this signed-in user."""
    attachment = db.session.get(SessionAttachment, attachment_id)
    if attachment is None:
        return None
    from models import TroubleshootingSession

    row = db.session.get(TroubleshootingSession, attachment.session_id)
    if row is None or row.user_id != user_id:
        return None
    return attachment
