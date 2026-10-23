# Campus Lost & Found

A modern full-stack Lost and Found Management System for college campuses, built with Flask, SQLite, Jinja, HTML, CSS, and JavaScript.

This project turns a basic student utility into a polished product-style web app: students can sign up, report lost items, report found items, browse a searchable dashboard, view item details, and mark items as resolved. Admins can review platform activity, track statistics, and remove inappropriate posts.

## Resume Description

Built a full-stack Lost and Found Management System for college students using Flask, SQLite, Jinja, HTML, CSS, and JavaScript. Implemented secure authentication, image uploads, admin moderation, searchable dashboards, responsive product-style UI, and deployable architecture with modular Flask blueprints.

## Features

- Student/admin authentication with signup, login, logout, and Werkzeug password hashing
- Separate student login (`/login`) and admin login (`/admin/login`)
- Lost item reporting with item details, date, category, location, and optional image upload
- Found item reporting with the same structured workflow
- Searchable dashboard with separate lost and found sections
- Filters by category and status
- Item details page with contact information and report metadata
- Resolve and reopen actions for item owners and admins
- Ownership claim form for found items, with evidence reviewed by admins
- Admin approval/rejection workflow; approved claims resolve the report
- Audit log for claim reviews, resolution, reopening, and moderation actions
- Admin dashboard with platform statistics and moderation controls
- Flash messages for validation, success, and error feedback
- Secure upload handling with file type validation and sanitized filenames
- Mobile-responsive, recruiter-friendly UI with modern cards, spacing, and dark mode
- TF-IDF cosine matching over report titles/descriptions with category, color, and campus-zone bonuses
- Configurable match notification threshold (0.45) and optional SMTP email alerts
- Matching found reports email the lost reporter at the email saved on their account
- Found-item safekeeping location
- Pagination for cleaner browsing on larger data sets
- Optional SMTP-based email notifications

## Tech Stack

### Backend

- Python
- Flask
- SQLite
- Jinja2
- Werkzeug security utilities

### Frontend

- HTML5
- CSS3
- Vanilla JavaScript

### Deployment

- Gunicorn
- Render

## Paper-Based Design

The implementation follows the attached paper's three-layer Flask/Jinja/SQLite approach. It uses a unified item table, structured categories, server-side upload validation, searchable reports, TF-IDF text matching with attribute bonuses, optional email alerts, and an admin-reviewed claim process. Match scores are suggestions only; administrators should verify identity in person before releasing property.

The paper's institutional email OTP flow, performance study, and reported pilot metrics are not represented as implemented or independently reproduced here. This project does not claim the paper's measured accuracy, recovery rate, or response times.

## Product Highlights

- Modular Flask structure using blueprints
- Beginner-friendly project organization
- Clean, startup-style landing page
- Glassmorphism-inspired UI with modern gradients and strong visual hierarchy
- Responsive layout for desktop, tablet, and mobile
- Admin-ready moderation workflow

## Screenshots

Add screenshots to a folder like `screenshots/` and reference them here.

Suggested screenshots:

- `screenshots/landing-page.png`
- `screenshots/dashboard.png`
- `screenshots/report-form.png`
- `screenshots/item-details.png`
- `screenshots/admin-dashboard.png`

Example markdown after you capture them:

```md
![Landing Page](screenshots/landing-page.png)
![Dashboard](screenshots/dashboard.png)
![Report Form](screenshots/report-form.png)
![Item Details](screenshots/item-details.png)
![Admin Dashboard](screenshots/admin-dashboard.png)
```

## Project Structure

```text
.
├── app.py
├── setup_db.py
├── seed_sample_data.py
├── requirements.txt
├── render.yaml
├── README.md
└── lost_and_found/
    ├── __init__.py
    ├── admin.py
    ├── auth.py
    ├── db.py
    ├── items.py
    ├── schema.sql
    ├── utils.py
    ├── static/
    │   ├── script.js
    │   ├── style.css
    │   └── uploads/
    └── templates/
        ├── base.html
        ├── landing.html
        ├── dashboard.html
        ├── admin/
        ├── auth/
        └── items/
```

## Installation

### 1. Clone the repository

```bash
git clone <your-repo-url>
cd lost-and-found
```

### 2. Create and activate a virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

On Windows:

```bash
.venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Initialize the database

```bash
python setup_db.py
```

The app also initializes its schema at startup. Existing SQLite databases are upgraded with the new item fields and claim/audit tables.

### 5. Load sample data

```bash
python seed_sample_data.py
```

### 6. Run the app

```bash
python app.py
```

### 7. Open in browser

```text
http://127.0.0.1:5000
```

Start Flask with `python app.py` and visit this address so Jinja can render the templates. Opening a template file directly from disk will show raw template tags.

## Demo Credentials

### Default admin

- Email: `admin@campuslostandfound.com`
- Password: `admin123`

### Sample student users

Run `python seed_sample_data.py` to create sample users.

- Password for all sample student accounts: `student123`

## Environment Variables

You can create a `.env` file in the project root for custom configuration.

```env
SECRET_KEY=your-secret-key
DATABASE_PATH=lost_and_found.db
DEFAULT_ADMIN_NAME=Campus Admin
DEFAULT_ADMIN_EMAIL=admin@campuslostandfound.com
DEFAULT_ADMIN_PASSWORD=admin123
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your-email@example.com
SMTP_PASSWORD=your-app-password
SMTP_USE_TLS=true
MAIL_FROM=your-email@example.com
```

Match emails are sent when a new found report matches an open lost report and SMTP is configured. If SMTP is missing or delivery fails, the report is still saved and the app displays a warning.

## Deployment on Render

This project is ready to deploy on Render.

### Option 1: Using `render.yaml`

1. Push the project to GitHub
2. Create a new Render Web Service
3. Connect your repository
4. Render will read `render.yaml`
5. Set environment variables like `SECRET_KEY`
   - Set `DEFAULT_ADMIN_EMAIL` and `DEFAULT_ADMIN_PASSWORD` to your own secure admin credentials
   - Add SMTP variables if you need match email notifications
6. Deploy

### Option 2: Manual Render setup

- Build command: `pip install -r requirements.txt`
- Start command: `gunicorn app:app`

SQLite is convenient for a campus demo. For persistent production deployments, attach a persistent disk or migrate to PostgreSQL.

## Sample Data

The sample seed script creates:

- 4 student accounts
- 6 sample lost/found reports
- Different item categories and statuses
- Good demo content for screenshots and portfolio review

Run:

```bash
python seed_sample_data.py
```

## Validation and Security

- Passwords are hashed before storing in the database
- Email and password fields are validated on the server
- Image uploads are restricted to safe file types
- Uploaded filenames are sanitized and replaced with unique names
- File size is limited using Flask upload configuration
- Admin-only actions are protected with role checks

## Why This Project Is Strong for a Portfolio

- Shows end-to-end full-stack development
- Demonstrates backend routing, authentication, and database integration
- Includes real UI/UX refinement instead of default boilerplate styling
- Uses modular Flask architecture instead of a single large file
- Covers practical product concerns like admin moderation and secure uploads
- Is deployable and easy to demo

## Future Improvements

- Edit existing reports
- Real email verification and password reset flows
- PostgreSQL for production deployment
- Smarter AI matching with embeddings
- Saved alerts and real-time notifications
- User profile pages and report history
- REST API for mobile integration

## License

This project is open for educational and portfolio use. Add your preferred license if you plan to publish it publicly.
