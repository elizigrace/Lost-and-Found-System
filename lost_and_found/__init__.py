import os
from pathlib import Path

from flask import Flask, g
from dotenv import load_dotenv

from .auth import bp as auth_bp, load_logged_in_user
from .admin import bp as admin_bp
from .db import init_app as init_db_app
from .db import initialize_database
from .items import bp as items_bp
from .utils import CATEGORY_OPTIONS


def create_app(test_config=None):
    base_dir = Path(__file__).resolve().parent.parent
    load_dotenv(base_dir / ".env")

    app = Flask(__name__, instance_relative_config=False)

    database_name = os.environ.get("DATABASE_PATH", "lost_and_found.db")
    database_path = Path(database_name)
    if not database_path.is_absolute():
        database_path = base_dir / database_name

    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "change-me-in-production"),
        DATABASE=str(database_path),
        UPLOAD_FOLDER=str(base_dir / "lost_and_found" / "static" / "uploads"),
        MAX_CONTENT_LENGTH=5 * 1024 * 1024,
        ITEMS_PER_PAGE=6,
        SMTP_HOST=os.environ.get("SMTP_HOST", "").strip(),
        SMTP_PORT=int(os.environ.get("SMTP_PORT", "587")),
        SMTP_USERNAME=os.environ.get("SMTP_USERNAME", "").strip(),
        SMTP_PASSWORD=os.environ.get("SMTP_PASSWORD", "").strip(),
        SMTP_USE_TLS=os.environ.get("SMTP_USE_TLS", "true").lower() == "true",
        MAIL_FROM=os.environ.get("MAIL_FROM", "").strip(),
        DEFAULT_ADMIN_NAME=os.environ.get("DEFAULT_ADMIN_NAME", "Campus Admin"),
        DEFAULT_ADMIN_EMAIL=os.environ.get("DEFAULT_ADMIN_EMAIL", "admin@campuslostandfound.com"),
        DEFAULT_ADMIN_PASSWORD=os.environ.get("DEFAULT_ADMIN_PASSWORD", "admin123"),
    )

    if test_config:
        app.config.update(test_config)

    Path(app.config["UPLOAD_FOLDER"]).mkdir(parents=True, exist_ok=True)

    init_db_app(app)

    @app.before_request
    def before_request():
        # Load the logged-in user once per request so every blueprint can use g.user.
        load_logged_in_user()

    @app.context_processor
    def inject_template_helpers():
        return {
            "current_user": g.get("user"),
            "is_admin": bool(g.get("user") and g.user["is_admin"]),
            "category_options": CATEGORY_OPTIONS,
        }

    app.register_blueprint(auth_bp)
    app.register_blueprint(items_bp)
    app.register_blueprint(admin_bp)

    with app.app_context():
        initialize_database()

    return app
