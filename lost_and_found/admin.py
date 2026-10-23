from flask import Blueprint, flash, g, redirect, render_template, url_for

from .auth import admin_required
from .db import get_db
from .items import get_item_or_none
from .utils import build_match_suggestions, delete_image


bp = Blueprint("admin", __name__, url_prefix="/admin")


@bp.route("/")
@bp.route("/dashboard")
@admin_required
def dashboard():
    db = get_db()
    stats = {
        "users": db.execute("SELECT COUNT(*) AS total FROM users WHERE is_admin = 0").fetchone()["total"],
        "reports": db.execute("SELECT COUNT(*) AS total FROM items").fetchone()["total"],
        "lost": db.execute("SELECT COUNT(*) AS total FROM items WHERE item_type = 'lost'").fetchone()["total"],
        "found": db.execute("SELECT COUNT(*) AS total FROM items WHERE item_type = 'found'").fetchone()["total"],
        "open": db.execute("SELECT COUNT(*) AS total FROM items WHERE status = 'open'").fetchone()["total"],
        "resolved": db.execute("SELECT COUNT(*) AS total FROM items WHERE status = 'resolved'").fetchone()["total"],
        "pending_claims": db.execute("SELECT COUNT(*) AS total FROM claims WHERE status = 'pending'").fetchone()["total"],
    }
    pending_claims = db.execute(
        """SELECT claims.*, items.item_name, items.location, users.full_name, users.email
        FROM claims JOIN items ON items.id = claims.item_id
        JOIN users ON users.id = claims.claimant_id
        WHERE claims.status = 'pending' ORDER BY claims.created_at ASC"""
    ).fetchall()
    recent_items = db.execute(
        """
        SELECT items.*, users.full_name, users.email
        FROM items
        JOIN users ON users.id = items.user_id
        ORDER BY items.created_at DESC
        LIMIT 12
        """
    ).fetchall()

    return render_template(
        "admin/dashboard.html",
        stats=stats,
        recent_items=recent_items,
        smart_matches=build_match_suggestions(db, limit=6),
        pending_claims=pending_claims,
    )


@bp.route("/items/<int:item_id>/delete", methods=["POST"])
@admin_required
def delete_item(item_id):
    item = get_item_or_none(item_id)
    if item is None:
        flash("Item not found.", "error")
        return redirect(url_for("admin.dashboard"))

    if item["image_filename"]:
        delete_image(item["image_filename"])

    db = get_db()
    db.execute(
        "INSERT INTO audit_log (actor_id, action, entity_type, entity_id, details) VALUES (?, 'item_deleted', 'item', ?, ?)",
        (g.user["id"], item_id, item["item_name"]),
    )
    db.execute("DELETE FROM items WHERE id = ?", (item_id,))
    db.commit()
    flash("Item deleted successfully.", "success")
    return redirect(url_for("admin.dashboard"))


@bp.route("/claims/<int:claim_id>/<decision>", methods=["POST"])
@admin_required
def review_claim(claim_id, decision):
    if decision not in {"approve", "reject"}:
        flash("Unknown claim decision.", "error")
        return redirect(url_for("admin.dashboard"))

    db = get_db()
    claim = db.execute("SELECT * FROM claims WHERE id = ? AND status = 'pending'", (claim_id,)).fetchone()
    if claim is None:
        flash("That claim has already been reviewed or no longer exists.", "error")
        return redirect(url_for("admin.dashboard"))

    result = "approved" if decision == "approve" else "rejected"
    db.execute(
        "UPDATE claims SET status = ?, reviewed_by = ?, reviewed_at = datetime('now') WHERE id = ?",
        (result, g.user["id"], claim_id),
    )
    db.execute(
        "INSERT INTO audit_log (actor_id, action, entity_type, entity_id, details) VALUES (?, ?, 'claim', ?, ?)",
        (g.user["id"], f"claim_{result}", claim_id, f"item_id={claim['item_id']}; claimant_id={claim['claimant_id']}"),
    )
    if result == "approved":
        db.execute(
            "UPDATE items SET status = 'resolved', resolved_at = datetime('now'), updated_at = datetime('now') WHERE id = ?",
            (claim["item_id"],),
        )
        db.execute(
            "INSERT INTO audit_log (actor_id, action, entity_type, entity_id, details) VALUES (?, 'item_resolved', 'item', ?, ?)",
            (g.user["id"], claim["item_id"], f"approved_claim_id={claim_id}"),
        )
    db.commit()
    flash(f"Claim {result}. Verify the claimant's identity in person before releasing the item." if result == "approved" else "Claim rejected.", "success")
    return redirect(url_for("admin.dashboard"))
