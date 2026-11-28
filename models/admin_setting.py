from datetime import datetime

from extensions import db


class AdminSetting(db.Model):
    """Runtime switches an admin can change without editing the .env file."""

    __tablename__ = "admin_settings"

    key = db.Column(db.String(64), primary_key=True)
    value = db.Column(db.String(255), nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
