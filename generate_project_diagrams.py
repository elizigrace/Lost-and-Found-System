from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


OUT_DIR = Path("/Users/elizi/Desktop/lost and found/diagram_images")
OUT_DIR.mkdir(exist_ok=True)

WIDTH = 1800
HEIGHT = 1100
BG = "#f6f4ed"
PANEL = "#fffdf8"
INK = "#18232d"
MUTED = "#586875"
LINE = "#0d6c63"
ACCENT = "#d88c3f"
ALERT = "#b84b5b"
PURPLE = "#7445b8"


def load_font(size, bold=False):
    candidates = [
        "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf" if bold else "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/System/Library/Fonts/Supplemental/Helvetica.ttc",
    ]
    for path in candidates:
        try:
            return ImageFont.truetype(path, size=size)
        except Exception:
            pass
    return ImageFont.load_default()


TITLE_FONT = load_font(44, bold=True)
SUBTITLE_FONT = load_font(24)
BOX_TITLE_FONT = load_font(24, bold=True)
TEXT_FONT = load_font(20)
SMALL_FONT = load_font(17)


def canvas(title, subtitle):
    image = Image.new("RGB", (WIDTH, HEIGHT), BG)
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((30, 30, WIDTH - 30, HEIGHT - 30), radius=32, fill=PANEL, outline="#d7d8d3", width=2)
    draw.text((70, 60), title, font=TITLE_FONT, fill=INK)
    draw.text((70, 118), subtitle, font=SUBTITLE_FONT, fill=MUTED)
    return image, draw


def box(draw, xy, title, lines, fill="#ffffff", outline="#d9ddd9", title_fill=INK):
    x1, y1, x2, y2 = xy
    draw.rounded_rectangle(xy, radius=20, fill=fill, outline=outline, width=3)
    draw.text((x1 + 18, y1 + 14), title, font=BOX_TITLE_FONT, fill=title_fill)
    y = y1 + 54
    for line in lines:
        draw.text((x1 + 18, y), line, font=TEXT_FONT, fill=INK)
        y += 30


def actor(draw, center, label, color=LINE):
    x, y = center
    draw.ellipse((x - 26, y - 70, x + 26, y - 18), outline=color, width=4)
    draw.line((x, y - 18, x, y + 45), fill=color, width=4)
    draw.line((x - 45, y + 2, x + 45, y + 2), fill=color, width=4)
    draw.line((x, y + 45, x - 34, y + 92), fill=color, width=4)
    draw.line((x, y + 45, x + 34, y + 92), fill=color, width=4)
    tw = draw.textbbox((0, 0), label, font=TEXT_FONT)
    draw.text((x - (tw[2] - tw[0]) / 2, y + 105), label, font=TEXT_FONT, fill=INK)


def use_case(draw, xy, label, fill="#edf8f6", outline=LINE):
    x1, y1, x2, y2 = xy
    draw.ellipse(xy, fill=fill, outline=outline, width=3)
    words = label.split()
    lines = []
    current = ""
    for word in words:
        test = (current + " " + word).strip()
        if len(test) > 18 and current:
            lines.append(current)
            current = word
        else:
            current = test
    if current:
        lines.append(current)
    total_h = len(lines) * 24
    y = (y1 + y2) / 2 - total_h / 2
    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=SMALL_FONT)
        draw.text(((x1 + x2 - (bbox[2] - bbox[0])) / 2, y), line, font=SMALL_FONT, fill=INK)
        y += 24


def arrow(draw, start, end, color=LINE, width=4, label=None):
    x1, y1 = start
    x2, y2 = end
    draw.line((x1, y1, x2, y2), fill=color, width=width)
    import math
    angle = math.atan2(y2 - y1, x2 - x1)
    size = 16
    p1 = (x2 - size * math.cos(angle) + size * 0.6 * math.sin(angle), y2 - size * math.sin(angle) - size * 0.6 * math.cos(angle))
    p2 = (x2 - size * math.cos(angle) - size * 0.6 * math.sin(angle), y2 - size * math.sin(angle) + size * 0.6 * math.cos(angle))
    draw.polygon([end, p1, p2], fill=color)
    if label:
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        draw.rounded_rectangle((mx - 70, my - 16, mx + 70, my + 16), radius=10, fill=PANEL, outline="#d9ddd9")
        bbox = draw.textbbox((0, 0), label, font=SMALL_FONT)
        draw.text((mx - (bbox[2] - bbox[0]) / 2, my - 11), label, font=SMALL_FONT, fill=MUTED)


def database(draw, xy, title, lines):
    x1, y1, x2, y2 = xy
    draw.ellipse((x1, y1, x2, y1 + 36), fill="#f3eee2", outline=ACCENT, width=3)
    draw.rectangle((x1, y1 + 18, x2, y2 - 18), fill="#fdf8ee", outline=ACCENT, width=3)
    draw.ellipse((x1, y2 - 36, x2, y2), fill="#fdf8ee", outline=ACCENT, width=3)
    draw.text((x1 + 24, y1 + 52), title, font=BOX_TITLE_FONT, fill=INK)
    y = y1 + 96
    for line in lines:
        draw.text((x1 + 24, y), line, font=TEXT_FONT, fill=INK)
        y += 28


def note(draw, xy, lines):
    x1, y1, x2, y2 = xy
    draw.rounded_rectangle(xy, radius=18, fill="#fff8df", outline=ACCENT, width=3)
    y = y1 + 18
    for line in lines:
        draw.text((x1 + 16, y), line, font=SMALL_FONT, fill=INK)
        y += 24


def save(img, name):
    path = OUT_DIR / name
    img.save(path)
    return path


def draw_use_case():
    img, d = canvas("Use Case Diagram", "Actors and major functions in the college lost-and-found system")
    actor(d, (180, 430), "Student / Reporter")
    actor(d, (1600, 410), "Admin", color=ALERT)
    actor(d, (1600, 760), "Email Service", color=PURPLE)

    cases = [
        ((430, 220, 710, 320), "Report Lost Item"),
        ((430, 360, 710, 460), "Report Found Item"),
        ((430, 500, 710, 600), "Upload Item Image"),
        ((830, 230, 1110, 330), "View Dashboard"),
        ((830, 380, 1110, 480), "Review Suggested Matches"),
        ((830, 530, 1110, 630), "Confirm Match"),
        ((830, 680, 1110, 780), "Forgot Password"),
        ((1230, 300, 1510, 400), "Send Match Notification"),
        ((1230, 470, 1510, 570), "Email OTP Recovery"),
    ]
    for xy, label in cases:
        use_case(d, xy, label)

    for end in [(430, 270), (430, 410), (430, 550)]:
        arrow(d, (250, 430), end, color=MUTED, width=3)
    for end in [(1510, 350), (1110, 430), (1110, 580), (1110, 730), (1510, 520)]:
        arrow(d, (1530, 410), end, color=MUTED, width=3)
    arrow(d, (1520, 760), (1510, 350), color=PURPLE, width=3)
    arrow(d, (1520, 760), (1510, 520), color=PURPLE, width=3)
    return save(img, "use_case_diagram.png")


def draw_ur():
    img, d = canvas("UR / Class Diagram", "Core entities used by the system and their relationships")
    box(d, (90, 180, 520, 430), "AdminUser", ["id", "username", "email", "password_hash", "created_at"], fill="#eef8f6", outline=LINE)
    box(d, (660, 120, 1180, 520), "Item", [
        "id", "item_type", "item_name", "description", "category", "color",
        "location", "contact_name", "contact_email", "contact_phone",
        "image_path", "status", "matched_item_id", "match_score", "created_at"
    ], fill="#fffdf8", outline="#cfd6d2")
    box(d, (1300, 180, 1710, 430), "MatchNotification", ["id", "lost_item_id", "found_item_id", "score", "notified_at"], fill="#f6f0ff", outline=PURPLE)
    box(d, (90, 620, 560, 870), "AdminPasswordReset", ["id", "admin_user_id", "otp_hash", "expires_at", "verified", "created_at"], fill="#fff4f0", outline=ALERT)

    arrow(d, (520, 305), (660, 305), color=LINE, label="manages")
    arrow(d, (520, 720), (320, 430), color=ALERT, label="belongs to")
    arrow(d, (1180, 260), (1300, 260), color=PURPLE, label="lost_item_id")
    arrow(d, (1180, 350), (1300, 350), color=PURPLE, label="found_item_id")
    arrow(d, (1080, 520), (1080, 680), color=MUTED, label="matched_item_id")
    box(d, (900, 700, 1260, 880), "Self Link", ["Item can reference", "another Item when", "a match is confirmed"], fill="#f4f8fb", outline="#93a4b0")
    return save(img, "ur_class_diagram.png")


def draw_state():
    img, d = canvas("State Diagram", "Lifecycle of a lost or found report")
    states = [
        ((100, 470, 270, 560), "Draft", "#edf8f6", LINE),
        ((340, 470, 560, 560), "Submitted", "#fff8df", ACCENT),
        ((640, 470, 820, 560), "Open", "#eef4fb", "#6a8fb0"),
        ((920, 320, 1210, 420), "Suggested Match", "#f3ecff", PURPLE),
        ((920, 620, 1210, 720), "Notified", "#fff0f2", ALERT),
        ((1320, 470, 1570, 560), "Matched", "#edf8f6", LINE),
        ((1320, 760, 1570, 850), "Reopened", "#f5f6f8", "#7f8a94"),
    ]
    for xy, label, fill, outline in states:
        use_case(d, xy, label, fill=fill, outline=outline)
    arrow(d, (270, 515), (340, 515), label="submit")
    arrow(d, (560, 515), (640, 515), label="store")
    arrow(d, (820, 500), (920, 380), label="high score")
    arrow(d, (1070, 420), (1070, 620), label="email alert")
    arrow(d, (1210, 670), (1320, 515), label="admin confirms")
    arrow(d, (1450, 560), (1450, 760), label="reopen")
    arrow(d, (1320, 805), (820, 540), label="back to open")
    note(d, (120, 190, 570, 320), ["States represent how one item report moves", "from submission to suggested match, notification,", "manual admin confirmation, and reopening."])
    return save(img, "state_diagram.png")


def draw_activity():
    img, d = canvas("Activity Diagram", "Main reporting and matching workflow")
    use_case(d, (120, 110, 240, 190), "Start", fill="#eef8f6", outline=LINE)
    steps = [
        ((300, 90, 720, 180), "User fills report form"),
        ((300, 230, 720, 320), "Submit details and optional image"),
        ((300, 370, 720, 460), "Store item in database"),
        ((300, 510, 720, 600), "Run TF-IDF similarity matching"),
    ]
    for xy, label in steps:
        box(d, xy, label, [], fill="#ffffff", outline="#d7ddd9")
    box(d, (860, 500, 1220, 610), "Strong match found?", ["Decision"], fill="#fff8df", outline=ACCENT)
    box(d, (1320, 350, 1680, 460), "Create suggestion", ["Save candidate pair"], fill="#f3ecff", outline=PURPLE)
    box(d, (1320, 520, 1680, 660), "Send emails", ["Admin + lost reporter"], fill="#fff0f2", outline=ALERT)
    box(d, (1320, 730, 1680, 860), "Admin reviews and confirms", ["Mark items as matched"], fill="#eef8f6", outline=LINE)
    box(d, (860, 760, 1220, 860), "Keep report open", ["Wait for future match"], fill="#eef4fb", outline="#6a8fb0")
    use_case(d, (1530, 930, 1650, 1010), "End", fill="#eef8f6", outline=LINE)

    arrow(d, (240, 150), (300, 135))
    arrow(d, (510, 180), (510, 230))
    arrow(d, (510, 320), (510, 370))
    arrow(d, (510, 460), (510, 510))
    arrow(d, (720, 555), (860, 555))
    arrow(d, (1220, 540), (1320, 405), label="yes")
    arrow(d, (1220, 570), (1320, 590), label="yes")
    arrow(d, (1500, 660), (1500, 730))
    arrow(d, (1220, 810), (1530, 970), label="no")
    arrow(d, (1500, 860), (1590, 930))
    return save(img, "activity_diagram.png")


def draw_interaction():
    img, d = canvas("Interaction Diagram", "How major parts of the system exchange data")
    actor(d, (180, 480), "Reporter")
    actor(d, (1610, 480), "Admin", color=ALERT)
    box(d, (480, 260, 860, 700), "Flask Web App", [
        "Routes", "Forms", "Dashboard", "Forgot password", "Notification logic"
    ], fill="#eef8f6", outline=LINE)
    database(d, (960, 270, 1270, 690), "SQLite Database", [
        "items", "admin_users", "match_notifications", "admin_password_resets"
    ])
    box(d, (1360, 220, 1660, 360), "Matching Engine", ["TF-IDF", "Cosine similarity", "Metadata weighting"], fill="#f3ecff", outline=PURPLE)
    box(d, (1360, 640, 1660, 800), "SMTP / Email Service", ["Match alerts", "OTP recovery"], fill="#fff0f2", outline=ALERT)

    arrow(d, (250, 480), (480, 420), color=MUTED, label="submit report")
    arrow(d, (860, 430), (960, 430), color=LINE, label="save / fetch")
    arrow(d, (860, 330), (1360, 290), color=PURPLE, label="score matches")
    arrow(d, (1660, 720), (1550, 540), color=ALERT, label="deliver")
    arrow(d, (1360, 720), (860, 620), color=ALERT, label="send email")
    arrow(d, (1360, 290), (1270, 360), color=PURPLE, label="reads items")
    arrow(d, (1540, 410), (1450, 360), color=ALERT, label="login/review")
    return save(img, "interaction_diagram.png")


def draw_sequence():
    img, d = canvas("Sequence Diagram", "Order of events when a report is submitted and matched")
    participants = [
        ("Reporter", 180, MUTED),
        ("Flask App", 520, LINE),
        ("Database", 900, ACCENT),
        ("Matching Engine", 1260, PURPLE),
        ("Email Service", 1600, ALERT),
    ]
    for name, x, color in participants:
        box(d, (x - 110, 120, x + 110, 190), name, [], fill="#ffffff", outline=color)
        d.line((x, 190, x, 950), fill="#a6afb5", width=3)

    messages = [
        (180, 520, 250, "Submit lost/found report"),
        (520, 900, 320, "Store item"),
        (520, 1260, 400, "Compare with opposite list"),
        (1260, 900, 490, "Read candidate items"),
        (900, 1260, 560, "Return item data"),
        (1260, 520, 650, "Similarity score"),
        (520, 900, 740, "Save notification"),
        (520, 1600, 820, "Send alert emails"),
        (1600, 180, 900, "Notify reporter"),
        (1600, 520, 980, "Notify admin"),
    ]
    for x1, x2, y, label in messages:
        arrow(d, (x1, y), (x2, y), label=label)
    return save(img, "sequence_diagram.png")


def draw_deployment():
    img, d = canvas("Deployment Diagram", "Physical deployment view of the application")
    box(d, (120, 300, 430, 560), "Client Device", ["Browser", "Student / admin UI"], fill="#eef4fb", outline="#6a8fb0")
    box(d, (620, 220, 1080, 650), "Application Server", ["Flask app", "Matching logic", "OTP and email handlers", "Static file serving"], fill="#eef8f6", outline=LINE)
    database(d, (1180, 260, 1480, 620), "SQLite DB", ["items", "admin_users", "match_notifications", "admin_password_resets"])
    box(d, (620, 760, 1020, 930), "Uploads Storage", ["static/uploads", "item images"], fill="#fff8df", outline=ACCENT)
    box(d, (1260, 760, 1670, 930), "SMTP Mail Server", ["match notifications", "OTP emails"], fill="#fff0f2", outline=ALERT)

    arrow(d, (430, 430), (620, 430), color=MUTED, label="HTTP requests")
    arrow(d, (1080, 430), (1180, 430), color=LINE, label="SQL")
    arrow(d, (840, 650), (840, 760), color=ACCENT, label="images")
    arrow(d, (980, 650), (1340, 760), color=ALERT, label="SMTP")
    note(d, (140, 720, 500, 920), ["Simple local deployment:", "browser -> Flask app -> SQLite DB", "with optional SMTP for alerts and OTP recovery"])
    return save(img, "deployment_diagram.png")


def draw_system_architecture():
    img, d = canvas("System Architecture Diagram", "High-level architecture of the college lost-and-found management system")
    box(d, (90, 250, 420, 570), "Users", [
        "Students / staff",
        "Submit lost reports",
        "Submit found reports",
        "View public interface"
    ], fill="#eef4fb", outline="#6a8fb0")
    box(d, (90, 650, 420, 930), "Admin", [
        "Secure login",
        "Dashboard access",
        "Review matches",
        "Confirm / reopen items"
    ], fill="#fff0f2", outline=ALERT)

    box(d, (520, 170, 980, 1010), "Flask Application Layer", [
        "Presentation layer",
        "- Home page",
        "- Reporting forms",
        "- Admin login",
        "- Dashboard",
        "",
        "Business logic layer",
        "- Item validation",
        "- Image upload handling",
        "- Match suggestion workflow",
        "- OTP reset flow",
        "- Email trigger logic"
    ], fill="#eef8f6", outline=LINE)

    box(d, (1090, 160, 1450, 430), "Matching Module", [
        "TF-IDF vectorization",
        "Cosine similarity",
        "Category/color/location weighting",
        "Suggested match score"
    ], fill="#f3ecff", outline=PURPLE)
    database(d, (1090, 490, 1450, 860), "SQLite Database", [
        "items",
        "admin_users",
        "match_notifications",
        "admin_password_resets"
    ])
    box(d, (1520, 220, 1710, 430), "Image Storage", [
        "static/uploads",
        "Reported item photos"
    ], fill="#fff8df", outline=ACCENT)
    box(d, (1520, 560, 1710, 840), "Email / SMTP Service", [
        "Match notifications",
        "OTP delivery",
        "Admin alerts",
        "Reporter alerts"
    ], fill="#fff0f2", outline=ALERT)

    arrow(d, (420, 370), (520, 340), color="#6a8fb0", label="HTTP")
    arrow(d, (420, 790), (520, 780), color=ALERT, label="secure access")
    arrow(d, (980, 300), (1090, 300), color=PURPLE, label="match request")
    arrow(d, (1090, 350), (980, 390), color=PURPLE, label="score result")
    arrow(d, (980, 600), (1090, 620), color=LINE, label="read / write")
    arrow(d, (980, 470), (1520, 320), color=ACCENT, label="save images")
    arrow(d, (980, 760), (1520, 700), color=ALERT, label="send emails")
    note(d, (118, 70, 690, 150), [
        "Architecture summary:",
        "users interact with Flask UI, Flask stores reports in SQLite,",
        "matching logic analyzes item descriptions, and SMTP handles notifications and OTP recovery."
    ])
    return save(img, "system_architecture_diagram.png")


def main():
    paths = [
        draw_use_case(),
        draw_ur(),
        draw_state(),
        draw_activity(),
        draw_interaction(),
        draw_sequence(),
        draw_deployment(),
        draw_system_architecture(),
    ]
    for path in paths:
        print(path)


if __name__ == "__main__":
    main()
