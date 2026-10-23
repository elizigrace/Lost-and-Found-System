from werkzeug.security import generate_password_hash

from lost_and_found import create_app
from lost_and_found.db import get_db, initialize_database


USERS = [
    ("Aisha Thomas", "aisha@student.edu"),
    ("Rahul Mehta", "rahul@student.edu"),
    ("Maya George", "maya@student.edu"),
    ("Noah Kim", "noah@student.edu"),
]

ITEMS = [
    ("lost", "Blue Dell Laptop", "Dell Inspiron laptop with a college sticker on the lid.", "Electronics", "Library 2nd Floor", "2026-06-01", 1, "open"),
    ("lost", "Student ID Card", "College ID card for Maya George with a blue lanyard.", "ID Card", "Cafeteria", "2026-06-03", 3, "open"),
    ("found", "Black Water Bottle", "Metal bottle with a dent near the cap.", "Water Bottle", "Basketball Court", "2026-06-02", 2, "open"),
    ("found", "Blue Laptop", "Laptop found near the study tables with a campus sticker.", "Electronics", "Library 2nd Floor", "2026-06-02", 4, "open"),
    ("lost", "Car Keys", "A set of keys with a red superhero keychain.", "Keys", "Parking Lot B", "2026-05-30", 2, "resolved"),
    ("found", "Notebook Bundle", "Three engineering notebooks tied with a rubber band.", "Books", "Lab Block", "2026-06-04", 1, "open"),
]


def seed():
    db = get_db()
    db.execute("DELETE FROM items")
    db.execute("DELETE FROM users WHERE is_admin = 0")

    created_users = []
    for full_name, email in USERS:
        cursor = db.execute(
            """
            INSERT INTO users (full_name, email, password_hash, is_admin, created_at)
            VALUES (?, ?, ?, 0, datetime('now'))
            """,
            (full_name, email, generate_password_hash("student123")),
        )
        created_users.append(cursor.lastrowid)

    for item_type, item_name, description, category, location, incident_date, user_index, status in ITEMS:
        db.execute(
            """
            INSERT INTO items (
                user_id, item_type, item_name, description, category, location, date_of_incident,
                image_filename, status, created_at, updated_at, resolved_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, NULL, ?, datetime('now'), datetime('now'),
                CASE WHEN ? = 'resolved' THEN datetime('now') ELSE NULL END)
            """,
            (
                created_users[user_index - 1],
                item_type,
                item_name,
                description,
                category,
                location,
                incident_date,
                status,
                status,
            ),
        )

    db.commit()


if __name__ == "__main__":
    app = create_app()
    with app.app_context():
        initialize_database()
        seed()
    print("Sample data created successfully.")
    print("Student password for sample users: student123")
