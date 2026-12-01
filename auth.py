import hashlib
import sqlite3

DB_PATH = "hostelfixes_users.db"


def _hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def init_auth_db():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            full_name TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL,
            block TEXT DEFAULT 'Block A',
            room TEXT DEFAULT ''
        )
        """
    )
    # Pre-seed 2 demo accounts so you can log in instantly on stage
    demo_users = [
        ("warden", "Chief Warden", _hash_password("warden123"), "Warden / Supervisor", "All Blocks", "Admin"),
        ("student", "Aaradhy Srivastava", _hash_password("Aaradhy123"), "Student", "Block B", "304"),
    ]
    cur.executemany(
        """
        INSERT OR IGNORE INTO users (username, full_name, password_hash, role, block, room)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        demo_users,
    )
    conn.commit()
    conn.close()


def signup_user(username: str, full_name: str, password: str, role: str, block: str = "Block A", room: str = ""):
    if not username.strip() or not full_name.strip() or len(password) < 4:
        return False, "Fill all fields (password must be at least 4 characters)."
    try:
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO users (username, full_name, password_hash, role, block, room)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (username.strip().lower(), full_name.strip(), _hash_password(password), role, block, room.strip()),
        )
        conn.commit()
        conn.close()
        return True, "Account created! Switch to the Login tab to sign in."
    except sqlite3.IntegrityError:
        return False, "Username already exists. Please choose another."


def login_user(username: str, password: str, expected_role: str):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT username, full_name, role, block, room
        FROM users
        WHERE username = ? AND password_hash = ? AND role = ?
        """,
        (username.strip().lower(), _hash_password(password), expected_role),
    )
    row = cur.fetchone()
    conn.close()
    if row:
        return {
            "username": row[0],
            "full_name": row[1],
            "role": row[2],
            "block": row[3],
            "room": row[4],
        }
    return None
 