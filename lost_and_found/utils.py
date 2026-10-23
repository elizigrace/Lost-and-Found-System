import os
import re
import smtplib
from datetime import date
from email.message import EmailMessage
from pathlib import Path
from uuid import uuid4

from flask import current_app
from werkzeug.utils import secure_filename


CATEGORY_OPTIONS = [
    "ID / Access Cards",
    "Electronics",
    "Clothing / Accessories",
    "Books / Stationery",
    "Wallets / Bags",
    "Other",
    "Keys",
]

STATUS_OPTIONS = ["open", "resolved"]
MATCH_NOTIFICATION_THRESHOLD = 0.45
MATCH_CANDIDATE_FLOOR = 0.20
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}
EMAIL_PATTERN = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


def validate_email(email):
    return bool(EMAIL_PATTERN.match((email or "").strip().lower()))


def validate_password(password):
    return len(password or "") >= 6


def parse_incident_date(value):
    try:
        parsed = date.fromisoformat((value or "").strip())
    except ValueError:
        return None
    return parsed if parsed <= date.today() else None


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def save_image(file_storage):
    if not file_storage or not file_storage.filename:
        return None

    if not allowed_file(file_storage.filename):
        return None

    upload_dir = Path(current_app.config["UPLOAD_FOLDER"])
    upload_dir.mkdir(parents=True, exist_ok=True)

    original_name = secure_filename(file_storage.filename)
    extension = original_name.rsplit(".", 1)[1].lower()
    new_name = f"{uuid4().hex}.{extension}"
    file_storage.save(upload_dir / new_name)
    return new_name


def delete_image(filename):
    if not filename:
        return

    image_path = Path(current_app.config["UPLOAD_FOLDER"]) / filename
    if image_path.exists():
        image_path.unlink()


def normalize_text(value):
    return " ".join((value or "").lower().split())


def token_set(value):
    cleaned = normalize_text(value).replace("/", " ").replace("-", " ")
    return {token for token in cleaned.split() if token}


def match_score(left_item, right_item):
    """Score a pair using TF-IDF text similarity and the paper's field bonuses."""
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity

    left_text = " ".join(str(left_item[key] or "") for key in ("item_name", "description"))
    right_text = " ".join(str(right_item[key] or "") for key in ("item_name", "description"))
    try:
        matrix = TfidfVectorizer(stop_words="english", ngram_range=(1, 2)).fit_transform([left_text, right_text])
        text_similarity = float(cosine_similarity(matrix[0:1], matrix[1:2])[0][0])
    except ValueError:
        text_similarity = 0.0

    if text_similarity < MATCH_CANDIDATE_FLOOR:
        return 0.0

    category_bonus = 0.12 if normalize_text(left_item["category"]) == normalize_text(right_item["category"]) else 0.0
    color_bonus = 0.08 if left_item["color"] and normalize_text(left_item["color"]) == normalize_text(right_item["color"]) else 0.0
    location_bonus = 0.05 if left_item["location"] and normalize_text(left_item["location"]) == normalize_text(right_item["location"]) else 0.0
    return round(min(text_similarity * 0.75 + category_bonus + color_bonus + location_bonus, 0.99), 2)


def build_match_suggestions(db, limit=4):
    lost_items = db.execute(
        """
        SELECT items.*, users.full_name, users.email
        FROM items
        JOIN users ON users.id = items.user_id
        WHERE items.item_type = 'lost' AND items.status = 'open'
        ORDER BY items.created_at DESC
        """
    ).fetchall()
    found_items = db.execute(
        """
        SELECT items.*, users.full_name, users.email
        FROM items
        JOIN users ON users.id = items.user_id
        WHERE items.item_type = 'found' AND items.status = 'open'
        ORDER BY items.created_at DESC
        """
    ).fetchall()

    suggestions = []
    for lost_item in lost_items:
        for found_item in found_items:
            score = match_score(lost_item, found_item)
            if score >= MATCH_NOTIFICATION_THRESHOLD:
                suggestions.append(
                    {
                        "score": int(score * 100),
                        "lost": lost_item,
                        "found": found_item,
                    }
                )

    suggestions.sort(key=lambda item: item["score"], reverse=True)
    return suggestions[:limit]


def send_email_notification(recipient, subject, body):
    if not recipient:
        return False

    host = current_app.config.get("SMTP_HOST")
    username = current_app.config.get("SMTP_USERNAME")
    password = current_app.config.get("SMTP_PASSWORD")
    sender = current_app.config.get("MAIL_FROM") or username

    if not all([host, username, password, sender]):
        return False

    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = sender
    message["To"] = recipient
    message.set_content(body)

    try:
        with smtplib.SMTP(host, current_app.config.get("SMTP_PORT", 587)) as smtp:
            if current_app.config.get("SMTP_USE_TLS", True):
                smtp.starttls()
            smtp.login(username, password)
            smtp.send_message(message)
    except Exception:
        return False

    return True


def maybe_send_match_email(reporter_email, opposite_item, current_item):
    if not reporter_email or opposite_item is None:
        return False

    subject = f"Possible match for your {current_item['item_type']} item"
    body = (
        f"We found a possible match for your {current_item['item_type']} report.\n\n"
        f"Your item: {current_item['item_name']}\n"
        f"Possible match: {opposite_item['item_name']}\n"
        f"Category: {opposite_item['category']}\n"
        f"Location: {opposite_item['location']}\n\n"
        "Please log in to the Lost and Found portal to review the details."
    )
    return send_email_notification(reporter_email, subject, body)
