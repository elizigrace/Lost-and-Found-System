import sqlite3
from pathlib import Path

from flask import current_app, g
from werkzeug.security import check_password_hash, generate_password_hash


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
    return g.db


def close_db(_exception=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def initialize_database():
    db = get_db()
    schema_path = Path(__file__).with_name("schema.sql")
    # Using a SQL schema file keeps the database structure beginner-friendly and easy to inspect.
    db.executescript(schema_path.read_text(encoding="utf-8"))
    migrate_items_table(db)
    ensure_default_admin(db)
    db.commit()


def migrate_items_table(db):
    """Add paper-defined item attributes to databases created by earlier versions."""
    columns = {row["name"] for row in db.execute("PRAGMA table_info(items)").fetchall()}
    additions = {
        "color": "TEXT NOT NULL DEFAULT ''",
        "storage_location": "TEXT NOT NULL DEFAULT ''",
    }
    for name, definition in additions.items():
        if name not in columns:
            db.execute(f"ALTER TABLE items ADD COLUMN {name} {definition}")


def ensure_default_admin(db):
    admin_name = current_app.config.get("DEFAULT_ADMIN_NAME", "Campus Admin")
    admin_email = current_app.config.get("DEFAULT_ADMIN_EMAIL", "admin@campuslostandfound.com")
    admin_password = current_app.config.get("DEFAULT_ADMIN_PASSWORD", "admin123")

    row = db.execute("SELECT id, password_hash FROM users WHERE email = ?", (admin_email,)).fetchone()

    if row is None:
        db.execute(
            """
            INSERT INTO users (full_name, email, password_hash, is_admin, created_at)
            VALUES (?, ?, ?, 1, datetime('now'))
            """,
            (admin_name, admin_email, generate_password_hash(admin_password)),
        )
        return

    if not check_password_hash(row["password_hash"], admin_password):
        db.execute(
            "UPDATE users SET password_hash = ?, is_admin = 1 WHERE id = ?",
            (generate_password_hash(admin_password), row["id"]),
        )


def init_app(app):
    app.config.setdefault("DEFAULT_ADMIN_NAME", "Campus Admin")
    app.config.setdefault("DEFAULT_ADMIN_EMAIL", "admin@campuslostandfound.com")
    app.config.setdefault("DEFAULT_ADMIN_PASSWORD", "admin123")
    app.teardown_appcontext(close_db)
