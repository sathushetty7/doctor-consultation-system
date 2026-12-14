import os
import secrets
from flask import Flask, abort, render_template, request, session

from config import Config
from db import init_db
from routes.admin import admin_bp
from routes.auth import auth_bp
from routes.doctor import doctor_bp
from routes.patient import patient_bp


def create_app(test_config=None):
    """Create and configure the Flask application."""
    app = Flask(__name__)
    app.config.from_object(Config)

    if test_config is not None:
        app.config.update(test_config)

    init_db(app)

    # Register route blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(patient_bp)
    app.register_blueprint(doctor_bp)
    app.register_blueprint(admin_bp)

    def get_csrf_token():
        if "_csrf_token" not in session:
            session["_csrf_token"] = secrets.token_hex(16)
        return session["_csrf_token"]

    @app.context_processor
    def inject_template_globals():
        return {
            "csrf_token": get_csrf_token,
            "current_user": {
                "id": session.get("user_id"),
                "full_name": session.get("full_name"),
                "email": session.get("email"),
                "role": session.get("role"),
            }
            if "user_id" in session
            else None,
        }

    @app.before_request
    def verify_csrf():
        if app.config.get("TESTING") and not app.config.get("ENFORCE_CSRF_IN_TESTS"):
            return
        if request.method == "POST":
            token = session.get("_csrf_token")
            submitted = request.form.get("_csrf_token")
            if not token or not submitted or not secrets.compare_digest(token, submitted):
                abort(403, description="Invalid or missing security token. Please refresh and try again.")

    @app.errorhandler(403)
    def forbidden(error):
        return (
            render_template(
                "error.html",
                code=403,
                title="Access Denied",
                message=getattr(error, "description", "You do not have permission to view this page."),
            ),
            403,
        )

    @app.errorhandler(404)
    def page_not_found(error):
        return (
            render_template(
                "error.html",
                code=404,
                title="Page Not Found",
                message="The page or record you requested could not be found.",
            ),
            404,
        )

    @app.errorhandler(500)
    def internal_error(error):
        return (
            render_template(
                "error.html",
                code=500,
                title="Unexpected Error",
                message="An internal server error occurred. Please try again later.",
            ),
            500,
        )

    return app


app = create_app()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5001))
    app.run(debug=True, port=port)
