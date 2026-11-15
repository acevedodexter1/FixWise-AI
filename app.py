import os

from flask import Flask, render_template
from flask_wtf.csrf import CSRFError
from werkzeug.exceptions import RequestEntityTooLarge

from config import Config
from extensions import csrf, db, login_manager
from routes.admin import admin_bp
from routes.ai import ai_bp
from routes.auth import auth_bp
from routes.devices import devices_bp
from routes.home import home_bp
from routes.troubleshoot import troubleshoot_bp
from routes.history import history_bp
from routes.reports import reports_bp
from services.i18n_service import get_language, translate


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    @app.context_processor
    def inject_language_helpers():
        return {"tr": translate, "current_language": get_language}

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
        Device,
        Feedback,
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

    with app.app_context():
        db.create_all()

    return app


app = create_app()

if __name__ == "__main__":
    # Debug (and the reloader/debugger) is off unless FLASK_DEBUG=1. Binds to localhost unless HOST is set.
    # For real deployment use a production server (e.g. gunicorn/waitress), not app.run().
    app.run(host=os.getenv("HOST", "127.0.0.1"), port=int(os.getenv("PORT", "5000")), debug=Config.DEBUG)
