from functools import wraps

from flask import Blueprint, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from .db import get_db
from .utils import validate_email, validate_password


bp = Blueprint("auth", __name__)


def load_logged_in_user():
    user_id = session.get("user_id")
    if user_id is None:
        g.user = None
        return

    g.user = get_db().execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()


def login_required(view):
    @wraps(view)
    def wrapped_view(**kwargs):
        if g.get("user") is None:
            flash("Please log in to continue.", "error")
            return redirect(url_for("auth.login"))
        return view(**kwargs)

    return wrapped_view


def admin_required(view):
    @wraps(view)
    def wrapped_view(**kwargs):
        if g.get("user") is None or not g.user["is_admin"]:
            flash("Admin access is required for that page.", "error")
            return redirect(url_for("auth.admin_login"))
        return view(**kwargs)

    return wrapped_view


@bp.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        error = None
        if not full_name:
            error = "Full name is required."
        elif not validate_email(email):
            error = "Enter a valid email address."
        elif not validate_password(password):
            error = "Password must be at least 6 characters long."
        elif password != confirm_password:
            error = "Passwords do not match."

        db = get_db()
        existing_user = db.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
        if error is None and existing_user:
            error = "An account with that email already exists."

        if error is None:
            db.execute(
                """
                INSERT INTO users (full_name, email, password_hash, created_at)
                VALUES (?, ?, ?, datetime('now'))
                """,
                (full_name, email, generate_password_hash(password)),
            )
            db.commit()
            flash("Account created successfully. Please log in.", "success")
            return redirect(url_for("auth.login"))

        flash(error, "error")

    return render_template("auth/signup.html")


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        db = get_db()
        user = db.execute("SELECT * FROM users WHERE email = ? AND is_admin = 0", (email,)).fetchone()

        if user is None or not check_password_hash(user["password_hash"], password):
            flash("Invalid email or password.", "error")
            return render_template("auth/login.html")

        session.clear()
        session["user_id"] = user["id"]
        flash(f"Welcome back, {user['full_name'].split()[0]}!", "success")
        return redirect(url_for("items.dashboard"))

    return render_template("auth/login.html")


@bp.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = get_db().execute(
            "SELECT * FROM users WHERE email = ? AND is_admin = 1", (email,)
        ).fetchone()
        if user is None or not check_password_hash(user["password_hash"], password):
            flash("Admin email or password was not recognized.", "error")
            return render_template("auth/admin_login.html")

        session.clear()
        session["user_id"] = user["id"]
        flash("Signed in to the admin area.", "success")
        return redirect(url_for("admin.dashboard"))

    return render_template("auth/admin_login.html")


@bp.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("items.landing"))
