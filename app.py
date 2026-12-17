import os

from flask import Flask, render_template, request, session, url_for
from flask_login import current_user
from flask_wtf.csrf import CSRFError
from sqlalchemy import inspect, text
from sqlalchemy.exc import SQLAlchemyError
from werkzeug.exceptions import RequestEntityTooLarge

from config import Config, validate_ai_base_url
from extensions import csrf, db, login_manager
from routes.admin import admin_bp
from routes.ai import ai_bp
from routes.auth import auth_bp
from routes.devices import devices_bp
from routes.home import home_bp
from routes.troubleshoot import troubleshoot_bp
from routes.history import history_bp, sidebar_item
from routes.reports import reports_bp
from services.i18n_service import get_language, translate, translate_conversation
from services import time_service
from services.conversation_title_service import display_title


def _ensure_conversation_metadata_columns():
    """Add conversation metadata to existing databases before ORM requests use it."""
    columns = {
        column["name"]
        for column in inspect(db.engine).get_columns("troubleshooting_sessions")
    }
    if "title" not in columns:
        with db.engine.begin() as connection:
            connection.execute(text(
                "ALTER TABLE troubleshooting_sessions ADD COLUMN title VARCHAR(80)"
            ))
    if "pinned" not in columns:
        with db.engine.begin() as connection:
            connection.execute(text(
                "ALTER TABLE troubleshooting_sessions "
                "ADD COLUMN pinned BOOLEAN NOT NULL DEFAULT FALSE"
            ))


def _ensure_device_metadata_columns():
    """Add device usage/default metadata to existing databases before ORM requests use it."""
    columns = {
        column["name"]
        for column in inspect(db.engine).get_columns("devices")
    }
    statements = []
    if "source" not in columns:
        statements.append(
            "ALTER TABLE devices ADD COLUMN source VARCHAR(20) NOT NULL DEFAULT 'manual'"
        )
    if "is_default" not in columns:
        statements.append(
            "ALTER TABLE devices ADD COLUMN is_default BOOLEAN NOT NULL DEFAULT FALSE"
        )
    if "use_count" not in columns:
        statements.append(
            "ALTER TABLE devices ADD COLUMN use_count INTEGER NOT NULL DEFAULT 0"
        )
    if "last_used_at" not in columns:
        # PostgreSQL rejects DATETIME (it needs TIMESTAMP). Keep the plain form on
        # SQLite/MySQL, which do not all support ADD COLUMN IF NOT EXISTS.
        if db.engine.dialect.name == "postgresql":
            statements.append(
                "ALTER TABLE devices ADD COLUMN IF NOT EXISTS last_used_at TIMESTAMP"
            )
        else:
            statements.append(
                "ALTER TABLE devices ADD COLUMN last_used_at TIMESTAMP"
            )
    if not statements:
        return
    with db.engine.begin() as connection:
        for statement in statements:
            connection.execute(text(statement))


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    # Fail fast on an unsafe endpoint instead of silently sending the key to the wrong place.
    validate_ai_base_url(Config.AI_BASE_URL)

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    @app.context_processor
    def inject_language_helpers():
        return {
            "tr": translate,
            "tc": translate_conversation,
            "current_language": get_language,
            "conversation_title": display_title,
        }

    app.jinja_env.filters["local_datetime"] = time_service.format_datetime

    @app.context_processor
    def inject_sidebar_history():
        """Recent saved chats and the current thread for the desktop sidebar."""
        empty = {
            "sidebar_sessions": [],
            "sidebar_thread": None,
            "sidebar_status_labels": {},
            "sidebar_active_session_id": None,
        }
        endpoint = request.endpoint or ""
        if not current_user.is_authenticated or endpoint.startswith("admin."):
            return empty
        from models import TroubleshootingSession

        try:
            pinned_rows = (
                TroubleshootingSession.query.filter_by(user_id=current_user.id)
                .filter_by(pinned=True)
                .order_by(TroubleshootingSession.created_at.desc())
                .all()
            )
            recent_rows = (
                TroubleshootingSession.query.filter_by(user_id=current_user.id, pinned=False)
                .order_by(TroubleshootingSession.created_at.desc())
                .limit(12)
                .all()
            )
        except SQLAlchemyError:
            db.session.rollback()
            pinned_rows = []
            recent_rows = []
        thread_state = session.get("ts")
        route_session_id = (request.view_args or {}).get("session_id")
        active_session_id = route_session_id
        if active_session_id is None and isinstance(thread_state, dict):
            active_session_id = thread_state.get("db_id")
        sessions = [
            sidebar_item(row, active_session_id)
            for row in pinned_rows + recent_rows
        ]

        thread = None
        ts = thread_state
        if isinstance(ts, dict) and ts.get("problem"):
            entries = [{"role": "user", "text": str(ts["problem"])[:160]}]
            for item in (ts.get("history") or [])[-5:]:
                if not isinstance(item, dict):
                    continue
                entries.append({"role": "bot", "text": str(item.get("text") or "")[:160]})
                entries.append({"role": "user", "text": str(item.get("answer") or "")[:160]})
            thread = {
                "id": ts.get("db_id"),
                "title": display_title(None, ts["problem"], ts.get("category", "unknown")),
                "entries": entries[-8:],
            }

        return {
            "sidebar_sessions": sessions,
            "sidebar_thread": thread,
            "sidebar_active_session_id": active_session_id,
            "sidebar_status_labels": {
                "ACTIVE": "In progress", "RESOLVED": "Resolved",
                "ESCALATED": "Referred", "UNRESOLVED": "Not finished",
            },
        }

    @app.errorhandler(CSRFError)
    def csrf_failed(error):
        return render_template(
            "error.html",
            code=400,
            title="Your form expired",
            message="Your form expired or was invalid. Go back, refresh the page and try again.",
        ), 400

    @app.errorhandler(RequestEntityTooLarge)
    def too_large(error):
        limit = app.config["MAX_CONTENT_LENGTH"] // (1024 * 1024)
        return render_template(
            "error.html",
            code=413,
            title="File too large",
            message=f"That file is larger than {limit} MB. Go back and choose a smaller screenshot.",
        ), 413

    @app.errorhandler(404)
    def not_found(error):
        return render_template(
            "error.html",
            code=404,
            title="Page not found",
            message="The page you are looking for does not exist or has moved.",
        ), 404

    @app.errorhandler(500)
    def server_error(error):
        db.session.rollback()
        app.logger.exception("Unhandled server error")
        return render_template(
            "error.html",
            code=500,
            title="Something went wrong",
            message="Please go back and try again. If the problem continues, try again later.",
        ), 500

    from models import (  # noqa: F401  (registers all the tables)
        AdminAudit,
        AdminSetting,
        Device,
        Feedback,
        SessionAttachment,
        SessionDevice,
        TroubleshootingAnswer,
        TroubleshootingSession,
        TroubleshootingStep,
        User,
    )

    app.register_blueprint(home_bp)
    app.register_blueprint(troubleshoot_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(history_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(ai_bp)
    app.register_blueprint(devices_bp)
    app.register_blueprint(admin_bp)

    @app.get("/healthz")
    def health_check():
        # Include the database so Render only routes traffic to a ready instance.
        db.session.execute(text("SELECT 1"))
        return {"status": "ok"}, 200

    with app.app_context():
        db.create_all()
        _ensure_conversation_metadata_columns()
        _ensure_device_metadata_columns()

    return app


app = create_app()

if __name__ == "__main__":
    # Debug (and the reloader/debugger) is off unless FLASK_DEBUG=1. Binds to localhost unless HOST is set.
    # For real deployment use a production server (e.g. gunicorn/waitress), not app.run().
    app.run(host=os.getenv("HOST", "127.0.0.1"), port=int(os.getenv("PORT", "5000")), debug=Config.DEBUG)
