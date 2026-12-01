import hashlib
import hmac
import os
import secrets
import sqlite3
import time

DB_PATH = "hostelfixes_users.db"
PBKDF2_ITERATIONS = 600_000
MAX_LOGIN_ATTEMPTS = 5
LOCKOUT_SECONDS = 60

_FAILED_ATTEMPTS: dict[str, list[float]] = {}


def _hash_password(password: str, salt: bytes | None = None) -> str:
    """Hash password using salted PBKDF2-HMAC-SHA256."""
    if salt is None:
        salt = secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.strip().encode("utf-8"), salt, PBKDF2_ITERATIONS)
    return f"{salt.hex()}:{dk.hex()}"


def _verify_password(password: str, stored_hash: str) -> bool:
    """Constant-time password verification."""
    try:
        salt_hex, dk_hex = stored_hash.split(":")
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(dk_hex)
        actual = hashlib.pbkdf2_hmac("sha256", password.strip().encode("utf-8"), salt, PBKDF2_ITERATIONS)
        return hmac.compare_digest(actual, expected)
    except ValueError:
        return False


def _is_rate_limited(username: str) -> bool:
    now = time.time()
    attempts = [t for t in _FAILED_ATTEMPTS.get(username, []) if now - t < LOCKOUT_SECONDS]
    _FAILED_ATTEMPTS[username] = attempts
    return len(attempts) >= MAX_LOGIN_ATTEMPTS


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
    demo_warden_pw = os.getenv("DEMO_WARDEN_PASS")
    demo_student_pw = os.getenv("DEMO_STUDENT_PASS")
    demo_users = []
    if demo_warden_pw:
        demo_users.append(("warden", "Chief Warden", _hash_password(demo_warden_pw), "Warden / Supervisor", "All Blocks", "Admin"))
    if demo_student_pw:
        demo_users.append(("student", "Aarav Sharma", _hash_password(demo_student_pw), "Student", "Block B", "304"))
    if demo_users:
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
    clean_user = username.strip().lower()
    clean_name = full_name.strip()
    if not clean_user.isalnum() or len(clean_user) < 3:
        return False, "Username must be at least 3 alphanumeric characters."
    if not clean_name or len(password.strip()) < 8:
        return False, "Full name is required and password must be at least 8 characters."
    try:
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO users (username, full_name, password_hash, role, block, room)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (clean_user, clean_name, _hash_password(password), role, block, room.strip()[:10]),
        )
        conn.commit()
        conn.close()
        return True, "Account created securely. Switch to Login to sign in."
    except sqlite3.IntegrityError:
        return False, "Username already exists. Please choose another."


def login_user(username: str, password: str, expected_role: str | None = None):
    clean_user = username.strip().lower()
    if _is_rate_limited(clean_user):
        return {"error": "Too many failed attempts. Please wait 60 seconds."}

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "SELECT username, full_name, password_hash, role, block, room FROM users WHERE username = ?",
        (clean_user,),
    )
    row = cur.fetchone()
    conn.close()

    if row and _verify_password(password, row[2]):
        _FAILED_ATTEMPTS.pop(clean_user, None)
        return {
            "username": row[0],
            "full_name": row[1],
            "role": row[3],
            "block": row[4],
            "room": row[5],
        }

    _FAILED_ATTEMPTS.setdefault(clean_user, []).append(time.time())
    return None