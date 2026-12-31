from datetime import datetime, timezone
import sqlite3
from werkzeug.security import check_password_hash, generate_password_hash
from db import get_conn

def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%H:%M:%S")

def register_user(db_path, username: str, password: str):
    pw_hash = generate_password_hash(password)
    try:
        with get_conn(db_path) as conn:
            conn.execute(
                "INSERT INTO users (username, password_hash, created_at) VALUES (?, ?, ?)",
                (username, pw_hash, now_utc()),
            )
            conn.commit()
        return True, None
    except sqlite3.IntegrityError:
        return False, "Ce nom d'utilisateur existe déjà."

def verify_user(db_path, username: str, password: str):
    with get_conn(db_path) as conn:
        row = conn.execute(
            "SELECT username, password_hash FROM users WHERE username = ? COLLATE NOCASE",
            (username,),
        ).fetchone()
    if not row or not check_password_hash(row["password_hash"], password):
        return None
    return row["username"]

def list_users(db_path, exclude_user: str = "", query: str = ""):
    q = f"%{(query or '').strip()}%"
    with get_conn(db_path) as conn:
        rows = conn.execute(
            """
            SELECT username FROM users
            WHERE LOWER(username) != LOWER(?)
              AND (? = '%%' OR username LIKE ? COLLATE NOCASE)
            ORDER BY username ASC
            """,
            (exclude_user, q, q),
        ).fetchall()
    return [r["username"] for r in rows]
