from lost_and_found import create_app
from lost_and_found.db import initialize_database


app = create_app()


if __name__ == "__main__":
    with app.app_context():
        initialize_database()
    print("Database initialized successfully.")
    print("Default admin login: admin@campuslostandfound.com / admin123")
