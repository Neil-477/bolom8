import sqlite3
from pathlib import Path
from datetime import date, datetime

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "bloomguard.db"

def get_connection():
    conn = sqlite3.connect(DB_PATH, timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS passports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                cluster_id TEXT NOT NULL UNIQUE,
                crop_name TEXT NOT NULL DEFAULT 'Green Chilli',
                location TEXT NOT NULL,
                registration_date TEXT NOT NULL,
                notes TEXT DEFAULT ''
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS observations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                passport_id INTEGER NOT NULL,
                observation_date TEXT NOT NULL,
                image_path TEXT NOT NULL,
                notes TEXT DEFAULT '',
                demo_status TEXT NOT NULL DEFAULT 'GREY – IMAGE QUALITY ISSUE',
                created_at TEXT NOT NULL,
                FOREIGN KEY(passport_id) REFERENCES passports(id) ON DELETE CASCADE
            )
        """)

def next_cluster_id():
    with get_connection() as conn:
        rows = conn.execute("SELECT cluster_id FROM passports").fetchall()
    nums = []
    for row in rows:
        try:
            nums.append(int(row["cluster_id"].split("-")[1]))
        except (IndexError, ValueError):
            pass
    return f"BG-{max(nums, default=0)+1:03d}"

def create_passport(crop_name, location, registration_date, notes):
    cluster_id = next_cluster_id()
    with get_connection() as conn:
        cur = conn.execute(
            "INSERT INTO passports(cluster_id,crop_name,location,registration_date,notes) VALUES(?,?,?,?,?)",
            (cluster_id, crop_name, location, str(registration_date), notes)
        )
        return cur.lastrowid, cluster_id

def list_passports(search=""):
    with get_connection() as conn:
        return conn.execute("""
            SELECT p.*, COUNT(o.id) AS observation_count
            FROM passports p LEFT JOIN observations o ON o.passport_id=p.id
            WHERE p.cluster_id LIKE ? OR p.location LIKE ? OR p.crop_name LIKE ?
            GROUP BY p.id ORDER BY p.id DESC
        """, (f"%{search}%",)*3).fetchall()

def get_passport(passport_id):
    with get_connection() as conn:
        return conn.execute("SELECT * FROM passports WHERE id=?", (passport_id,)).fetchone()

def update_passport_notes(passport_id, notes):
    with get_connection() as conn:
        conn.execute("UPDATE passports SET notes=? WHERE id=?", (notes, passport_id))

def delete_passport(passport_id):
    with get_connection() as conn:
        images = conn.execute("SELECT image_path FROM observations WHERE passport_id=?", (passport_id,)).fetchall()
        conn.execute("DELETE FROM passports WHERE id=?", (passport_id,))
    for row in images:
        try:
            Path(row["image_path"]).unlink(missing_ok=True)
        except OSError:
            pass

def add_observation(passport_id, observation_date, image_path, notes, status):
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO observations(passport_id,observation_date,image_path,notes,demo_status,created_at)
            VALUES(?,?,?,?,?,?)
        """, (passport_id, str(observation_date), str(image_path), notes, status, datetime.now().isoformat(timespec="seconds")))

def list_observations(passport_id):
    with get_connection() as conn:
        return conn.execute("""
            SELECT * FROM observations WHERE passport_id=?
            ORDER BY observation_date ASC, id ASC
        """, (passport_id,)).fetchall()

def get_observation(observation_id):
    with get_connection() as conn:
        return conn.execute("SELECT * FROM observations WHERE id=?", (observation_id,)).fetchone()

def update_observation_status(observation_id, status):
    with get_connection() as conn:
        conn.execute("UPDATE observations SET demo_status=? WHERE id=?", (status, observation_id))

def dashboard_stats():
    with get_connection() as conn:
        passports = conn.execute("SELECT COUNT(*) FROM passports").fetchone()[0]
        observations = conn.execute("SELECT COUNT(*) FROM observations").fetchone()[0]
        recent = conn.execute("""
            SELECT p.cluster_id,p.crop_name,p.location,MAX(o.observation_date) AS last_seen,
                   COUNT(o.id) AS observation_count
            FROM passports p LEFT JOIN observations o ON o.passport_id=p.id
            GROUP BY p.id ORDER BY COALESCE(last_seen,p.registration_date) DESC LIMIT 6
        """).fetchall()
        activity = conn.execute("""
            SELECT o.*,p.cluster_id FROM observations o JOIN passports p ON p.id=o.passport_id
            ORDER BY o.created_at DESC LIMIT 6
        """).fetchall()
        statuses = conn.execute("SELECT demo_status,COUNT(*) AS n FROM observations GROUP BY demo_status").fetchall()
        return passports, observations, recent, activity, statuses

def demo_exists():
    with get_connection() as conn:
        return conn.execute("SELECT 1 FROM passports WHERE cluster_id='BG-001'").fetchone() is not None

def add_demo_data():
    if demo_exists():
        return False
    pid, _ = create_passport("Green Chilli", "Belagavi, Karnataka", date.today(), "Demonstration passport. Sample entries are illustrative only.")
    # Pillow-generated placeholder images are clearly marked as demonstration images.
    from PIL import Image, ImageDraw
    upload_dir = BASE_DIR / "uploads"
    upload_dir.mkdir(exist_ok=True)
    for idx, label in enumerate(["DEMO OBSERVATION 1", "DEMO OBSERVATION 2", "DEMO OBSERVATION 3"]):
        img = Image.new("RGB", (900, 600), (225, 235, 218))
        draw = ImageDraw.Draw(img)
        draw.ellipse((310, 100, 590, 380), fill=(92, 135, 75), outline=(48, 86, 43), width=8)
        draw.ellipse((420, 210, 480, 270), fill=(255, 245, 220))
        draw.text((260, 450), label + " - NOT FIELD EVIDENCE", fill=(35, 65, 35))
        path = upload_dir / f"demo_BG001_{idx+1}.png"
        img.save(path)
        add_observation(pid, date.today(), path, "Illustrative sample image; not real field evidence.", "GREEN – MONITOR" if idx == 0 else "YELLOW – RECHECK")
    return True

def remove_demo_data():
    with get_connection() as conn:
        row = conn.execute("SELECT id FROM passports WHERE cluster_id='BG-001'").fetchone()
    if row:
        delete_passport(row["id"])
