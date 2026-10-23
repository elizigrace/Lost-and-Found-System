from math import ceil

from flask import Blueprint, flash, g, redirect, render_template, request, url_for

from .auth import login_required
from .db import get_db
from .utils import (
    CATEGORY_OPTIONS,
    STATUS_OPTIONS,
    build_match_suggestions,
    delete_image,
    match_score,
    maybe_send_match_email,
    MATCH_NOTIFICATION_THRESHOLD,
    parse_incident_date,
    save_image,
)


bp = Blueprint("items", __name__)


def fetch_items(item_type, query_text="", category="", status="", page=1, per_page=6):
    db = get_db()
    where_clauses = ["items.item_type = ?"]
    params = [item_type]

    if query_text:
        like_query = f"%{query_text.lower()}%"
        where_clauses.append("(LOWER(items.item_name) LIKE ? OR LOWER(items.category) LIKE ?)")
        params.extend([like_query, like_query])

    if category:
        where_clauses.append("items.category = ?")
        params.append(category)

    if status in STATUS_OPTIONS:
        where_clauses.append("items.status = ?")
        params.append(status)

    where_sql = " AND ".join(where_clauses)
    count = db.execute(f"SELECT COUNT(*) AS total FROM items WHERE {where_sql}", params).fetchone()["total"]
    total_pages = max(1, ceil(count / per_page)) if count else 1
    page = min(max(page, 1), total_pages)
    offset = (page - 1) * per_page

    items = db.execute(
        f"""
        SELECT items.*, users.full_name, users.email
        FROM items
        JOIN users ON users.id = items.user_id
        WHERE {where_sql}
        ORDER BY items.created_at DESC
        LIMIT ? OFFSET ?
        """,
        [*params, per_page, offset],
    ).fetchall()

    return {
        "items": items,
        "count": count,
        "page": page,
        "total_pages": total_pages,
    }


def get_item_or_none(item_id):
    return get_db().execute(
        """
        SELECT items.*, users.full_name, users.email
        FROM items
        JOIN users ON users.id = items.user_id
        WHERE items.id = ?
        """,
        (item_id,),
    ).fetchone()


def top_match_for_item(item):
    opposite_type = "found" if item["item_type"] == "lost" else "lost"
    candidates = get_db().execute(
        """
        SELECT items.*, users.full_name, users.email
        FROM items
        JOIN users ON users.id = items.user_id
        WHERE items.item_type = ? AND items.status = 'open' AND items.id != ?
        ORDER BY items.created_at DESC
        LIMIT 20
        """,
        (opposite_type, item["id"]),
    ).fetchall()

    best_match = None
    best_score = 0
    for candidate in candidates:
        # We only surface the strongest candidate to keep the details page focused and beginner-friendly.
        score = match_score(item, candidate)
        if score > best_score:
            best_score = score
            best_match = candidate

    if best_match and best_score >= MATCH_NOTIFICATION_THRESHOLD:
        return {"item": best_match, "score": int(best_score * 100), "raw_score": best_score}
    return None


@bp.route("/")
def landing():
    db = get_db()
    stats = {
        "total_items": db.execute("SELECT COUNT(*) AS total FROM items").fetchone()["total"],
        "lost_items": db.execute("SELECT COUNT(*) AS total FROM items WHERE item_type = 'lost'").fetchone()["total"],
        "found_items": db.execute("SELECT COUNT(*) AS total FROM items WHERE item_type = 'found'").fetchone()["total"],
        "resolved_items": db.execute("SELECT COUNT(*) AS total FROM items WHERE status = 'resolved'").fetchone()["total"],
    }
    featured_items = db.execute(
        """
        SELECT items.*, users.full_name
        FROM items
        JOIN users ON users.id = items.user_id
        ORDER BY items.created_at DESC
        LIMIT 4
        """
    ).fetchall()

    return render_template(
        "landing.html",
        stats=stats,
        featured_items=featured_items,
    )


@bp.route("/dashboard")
def dashboard():
    query_text = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()
    status = request.args.get("status", "").strip()
    lost_page = request.args.get("lost_page", default=1, type=int)
    found_page = request.args.get("found_page", default=1, type=int)
    per_page = 6

    lost_items = fetch_items("lost", query_text, category, status, lost_page, per_page)
    found_items = fetch_items("found", query_text, category, status, found_page, per_page)

    db = get_db()
    stats = {
        "total_items": db.execute("SELECT COUNT(*) AS total FROM items").fetchone()["total"],
        "lost_items": db.execute("SELECT COUNT(*) AS total FROM items WHERE item_type = 'lost'").fetchone()["total"],
        "found_items": db.execute("SELECT COUNT(*) AS total FROM items WHERE item_type = 'found'").fetchone()["total"],
        "resolved_items": db.execute("SELECT COUNT(*) AS total FROM items WHERE status = 'resolved'").fetchone()["total"],
    }

    return render_template(
        "dashboard.html",
        lost_items=lost_items,
        found_items=found_items,
        stats=stats,
        status_options=STATUS_OPTIONS,
        selected_filters={"q": query_text, "category": category, "status": status},
        smart_matches=build_match_suggestions(db),
    )


@bp.route("/report/<item_type>", methods=["GET", "POST"])
@login_required
def report_item(item_type):
    if item_type not in {"lost", "found"}:
        flash("That report type is not available.", "error")
        return redirect(url_for("items.dashboard"))

    if request.method == "POST":
        item_name = request.form.get("item_name", "").strip()
        description = request.form.get("description", "").strip()
        category = request.form.get("category", "").strip()
        location = request.form.get("location", "").strip()
        color = request.form.get("color", "").strip()
        storage_location = request.form.get("storage_location", "").strip()
        date_of_incident = request.form.get("date_of_incident", "").strip()

        error = None
        if not item_name:
            error = "Item name is required."
        elif len(description) < 15:
            error = "Description should be at least 15 characters long."
        elif category not in CATEGORY_OPTIONS:
            error = "Please choose a category."
        elif not location:
            error = "Location is required."
        elif parse_incident_date(date_of_incident) is None:
            error = "Enter a valid date that is not in the future."

        image_filename = save_image(request.files.get("image"))
        if request.files.get("image") and request.files.get("image").filename and image_filename is None:
            error = "Upload a PNG, JPG, JPEG, GIF, or WEBP image."

        if error:
            flash(error, "error")
            return render_template("items/report_form.html", item_type=item_type)

        db = get_db()
        cursor = db.execute(
            """
            INSERT INTO items (
                user_id, item_type, item_name, description, category, location,
                color, storage_location, date_of_incident, image_filename, status, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'open', datetime('now'), datetime('now'))
            """,
            (
                g.user["id"],
                item_type,
                item_name,
                description,
                category,
                location,
                color,
                storage_location,
                date_of_incident,
                image_filename,
            ),
        )
        db.commit()

        new_item = get_item_or_none(cursor.lastrowid)
        suggestion = top_match_for_item(new_item)
        if suggestion:
            opposite = suggestion["item"]
            lost_item = new_item if item_type == "lost" else opposite
            found_item = opposite if item_type == "lost" else new_item
            notified = False
            if item_type == "found":
                lost_owner = db.execute("SELECT email FROM users WHERE id = ?", (lost_item["user_id"],)).fetchone()
                notified = maybe_send_match_email(lost_owner["email"], found_item, lost_item) if lost_owner else False
            if notified:
                db.execute(
                    "INSERT OR IGNORE INTO match_notifications (lost_item_id, found_item_id, score) VALUES (?, ?, ?)",
                    (lost_item["id"], found_item["id"], suggestion["raw_score"]),
                )
                db.commit()
                flash("A possible match was found and an email was sent to the student who reported it lost.", "success")
            elif item_type == "found":
                flash("A possible match was found, but email could not be sent. Check the SMTP settings.", "warning")
            else:
                flash("Your report was saved. There is a possible match; the lost-item owner will be emailed when a found report matches.", "success")
        else:
            flash("Your report was saved successfully.", "success")

        return redirect(url_for("items.item_details", item_id=cursor.lastrowid))

    return render_template("items/report_form.html", item_type=item_type)


@bp.route("/items/<int:item_id>")
def item_details(item_id):
    item = get_item_or_none(item_id)
    if item is None:
        flash("Item not found.", "error")
        return redirect(url_for("items.dashboard"))

    match_suggestion = top_match_for_item(item) if item["status"] == "open" else None
    is_owner = bool(g.get("user") and g.user["id"] == item["user_id"])
    can_manage = bool(g.get("user") and (g.user["is_admin"] or is_owner))

    return render_template(
        "items/item_details.html",
        item=item,
        match_suggestion=match_suggestion,
        can_manage=can_manage,
        is_owner=is_owner,
        claims=get_db().execute(
            "SELECT claims.*, users.full_name FROM claims JOIN users ON users.id = claims.claimant_id WHERE claims.item_id = ? ORDER BY claims.created_at DESC",
            (item_id,),
        ).fetchall() if g.get("user") and g.user["is_admin"] else [],
    )


@bp.route("/items/<int:item_id>/claim", methods=["POST"])
@login_required
def submit_claim(item_id):
    item = get_item_or_none(item_id)
    if item is None or item["item_type"] != "found":
        flash("Only found items can receive ownership claims.", "error")
        return redirect(url_for("items.dashboard"))
    if item["user_id"] == g.user["id"]:
        flash("You cannot claim your own found report.", "error")
        return redirect(url_for("items.item_details", item_id=item_id))
    evidence = request.form.get("evidence_text", "").strip()
    if len(evidence) < 20:
        flash("Add at least 20 characters explaining how you can verify ownership.", "error")
        return redirect(url_for("items.item_details", item_id=item_id))

    db = get_db()
    existing = db.execute(
        "SELECT id FROM claims WHERE item_id = ? AND claimant_id = ? AND status = 'pending'",
        (item_id, g.user["id"]),
    ).fetchone()
    if existing:
        flash("You already have a pending claim for this item.", "error")
        return redirect(url_for("items.item_details", item_id=item_id))
    db.execute(
        "INSERT INTO claims (item_id, claimant_id, evidence_text) VALUES (?, ?, ?)",
        (item_id, g.user["id"], evidence),
    )
    db.commit()
    flash("Claim submitted. An admin will review it and verify ownership in person.", "success")
    return redirect(url_for("items.item_details", item_id=item_id))


@bp.route("/items/<int:item_id>/resolve", methods=["POST"])
@login_required
def resolve_item(item_id):
    item = get_item_or_none(item_id)
    if item is None:
        flash("Item not found.", "error")
        return redirect(url_for("items.dashboard"))

    if g.user["id"] != item["user_id"] and not g.user["is_admin"]:
        flash("You do not have permission to update that item.", "error")
        return redirect(url_for("items.item_details", item_id=item_id))

    db = get_db()
    db.execute(
        """
        UPDATE items
        SET status = 'resolved', resolved_at = datetime('now'), updated_at = datetime('now')
        WHERE id = ?
        """,
        (item_id,),
    )
    db.execute(
        "INSERT INTO audit_log (actor_id, action, entity_type, entity_id) VALUES (?, 'item_resolved', 'item', ?)",
        (g.user["id"], item_id),
    )
    db.commit()
    flash("Item marked as resolved.", "success")
    return redirect(url_for("items.item_details", item_id=item_id))


@bp.route("/items/<int:item_id>/reopen", methods=["POST"])
@login_required
def reopen_item(item_id):
    item = get_item_or_none(item_id)
    if item is None:
        flash("Item not found.", "error")
        return redirect(url_for("items.dashboard"))

    if g.user["id"] != item["user_id"] and not g.user["is_admin"]:
        flash("You do not have permission to update that item.", "error")
        return redirect(url_for("items.item_details", item_id=item_id))

    db = get_db()
    db.execute(
        """
        UPDATE items
        SET status = 'open', resolved_at = NULL, updated_at = datetime('now')
        WHERE id = ?
        """,
        (item_id,),
    )
    db.execute(
        "INSERT INTO audit_log (actor_id, action, entity_type, entity_id) VALUES (?, 'item_reopened', 'item', ?)",
        (g.user["id"], item_id),
    )
    db.commit()
    flash("Item reopened successfully.", "success")
    return redirect(url_for("items.item_details", item_id=item_id))


@bp.route("/items/<int:item_id>/delete-image", methods=["POST"])
@login_required
def delete_item_image(item_id):
    item = get_item_or_none(item_id)
    if item is None:
        flash("Item not found.", "error")
        return redirect(url_for("items.dashboard"))

    if g.user["id"] != item["user_id"] and not g.user["is_admin"]:
        flash("You do not have permission to update that item.", "error")
        return redirect(url_for("items.item_details", item_id=item_id))

    if item["image_filename"]:
        delete_image(item["image_filename"])
        db = get_db()
        db.execute(
            "UPDATE items SET image_filename = NULL, updated_at = datetime('now') WHERE id = ?",
            (item_id,),
        )
        db.commit()
        flash("Image removed from the report.", "success")

    return redirect(url_for("items.item_details", item_id=item_id))
