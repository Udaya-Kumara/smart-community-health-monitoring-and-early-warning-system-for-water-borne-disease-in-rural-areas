"""
Application entry point.
Uses the app-factory pattern for clean testability and modular blueprint registration.
"""

from dotenv import load_dotenv

load_dotenv()

from flask import Flask, render_template
from flask_wtf import CSRFProtect
from config import Config
from database.db import register_db


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    # --- Database ---
    register_db(app)

    # --- CSRF protection (global) ---
    CSRFProtect(app)

    # --- Register blueprints ---
    from routes.auth_routes import auth_bp
    from routes.dashboard_routes import dashboard_bp
    from routes.record_routes import records_bp
    from routes.report_routes import reports_bp
    from routes.user_routes import users_bp
    from routes.audit_routes import audit_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(records_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(users_bp)
    app.register_blueprint(audit_bp)

    # --- Error handlers ---
    @app.errorhandler(400)
    def bad_request(e):
        return render_template("errors/400.html"), 400

    @app.errorhandler(403)
    def forbidden(e):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(e):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def server_error(e):
        return render_template("errors/500.html"), 500

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(debug=True, host="0.0.0.0", port=5000)
