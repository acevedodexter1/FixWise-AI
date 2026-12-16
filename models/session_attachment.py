from datetime import datetime

from extensions import db


class SessionAttachment(db.Model):
    """An image the user attached to the first message of a troubleshooting session."""

    __tablename__ = "session_attachments"

    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(
        db.Integer, db.ForeignKey("troubleshooting_sessions.id"), nullable=False, index=True
    )
    filename = db.Column(db.String(120), nullable=False)
    mime_type = db.Column(db.String(30), nullable=False)
    size = db.Column(db.Integer, nullable=False)
    data = db.Column(db.LargeBinary, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now)
