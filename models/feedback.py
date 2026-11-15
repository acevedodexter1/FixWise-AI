from datetime import datetime

from extensions import db


class Feedback(db.Model):
    """A rating and optional comment tied to one completed, resolved browser session."""
    __tablename__ = "feedback"

    id = db.Column(db.Integer, primary_key=True)
    session_key = db.Column(db.String(64), nullable=False, unique=True, index=True)
    rating = db.Column(db.Integer, nullable=False)
    comment = db.Column(db.String(500), nullable=False, default="")
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, index=True)
