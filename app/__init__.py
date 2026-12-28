import os
from flask import Flask, render_template, jsonify
from sqlalchemy import text
from config import config_map
from app.extensions import db, login_manager, migrate, csrf
from app.models import User, District
from app.services.helpers import format_inr


def create_app(config_name: str = None) -> Flask:
    if config_name is None:
        config_name = os.environ.get("FLASK_ENV", "development")

    app = Flask(__name__, template_folder="templates", static_folder="static")
    app.config.from_object(config_map.get(config_name, config_map["default"]))

    os.makedirs(app.config["PG_UPLOAD_FOLDER"], exist_ok=True)
    os.makedirs(app.config["DISTRICT_UPLOAD_FOLDER"], exist_ok=True)
    os.makedirs(app.config["SAVED_MODELS_DIR"], exist_ok=True)

    # Extensions
    db.init_app(app)
    login_manager.init_app(app)
    migrate.init_app(app, db)
    csrf.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        try:
            return db.session.get(User, int(user_id))
        except (TypeError, ValueError):
            return None

    # Render health check: verifies both the Flask process and database connection.
    @app.get("/healthz")
    def healthz():
        try:
            db.session.execute(text("SELECT 1"))
            return jsonify({"status": "ok", "database": "connected"}), 200
        except Exception:
            db.session.rollback()
            app.logger.exception("Health check could not reach the database")
            return jsonify({"status": "error", "database": "unavailable"}), 503

    # Jinja filters & global helpers
    app.jinja_env.filters["inr"] = format_inr

    @app.context_processor
    def inject_globals():
        try:
            nav_districts = District.query.order_by(District.name.asc()).all()
        except Exception:
            nav_districts = []
        return {
            "nav_districts": nav_districts,
            "app_name": "TN Smart Stay",
            "app_tagline": "Find Your Stay. Explore 38 Districts. Predict Smart Property Prices.",
        }

    # Blueprints
    from app.routes.main import main_bp
    from app.routes.auth import auth_bp
    from app.routes.districts import districts_bp
    from app.routes.pg import pg_bp
    from app.routes.owner import owner_bp
    from app.routes.admin import admin_bp
    from app.routes.predictions import predictions_bp
    from app.routes.api import api_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(districts_bp)
    app.register_blueprint(pg_bp)
    app.register_blueprint(owner_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(predictions_bp)
    app.register_blueprint(api_bp)

    # Error handlers
    @app.errorhandler(403)
    def forbidden(_err):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(_err):
        return render_template("errors/404.html"), 404

    @app.errorhandler(413)
    def file_too_large(_err):
        return render_template("errors/500.html", message="Uploaded file exceeds the maximum allowed size limit (8 MB)."), 413

    @app.errorhandler(500)
    def server_error(_err):
        db.session.rollback()
        return render_template("errors/500.html"), 500

    return app
