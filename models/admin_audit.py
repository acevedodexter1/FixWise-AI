from datetime import datetime

from extensions import db


class AdminAudit(db.Model):
    """A short, permanent record of a control an admin used."""

    __tablename__ = "admin_audit"

    id = db.Column(db.Integer, primary_key=True)
    actor_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True, index=True)
    action = db.Column(db.String(60), nullable=False)
    target_type = db.Column(db.String(30), nullable=False, default="")
    target_id = db.Column(db.String(50), nullable=True)
    detail = db.Column(db.Text, nullable=False, default="")
    created_at = db.Column(db.DateTime, default=datetime.now, index=True)

    actor = db.relationship("User", backref=db.backref("admin_actions", lazy="dynamic"))
