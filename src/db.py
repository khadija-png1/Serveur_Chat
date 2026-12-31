import sqlite3
from pathlib import Path

def get_conn(db_path: Path):
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

def init_db(db_path: Path):
    with get_conn(db_path) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE COLLATE NOCASE,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sender TEXT NOT NULL,
                recipient TEXT NOT NULL DEFAULT 'ALL',
                suite TEXT NOT NULL DEFAULT 'AES-GCM',
                content TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        cols = [r["name"] for r in conn.execute("PRAGMA table_info(messages)").fetchall()]
        if "recipient" not in cols:
            conn.execute("ALTER TABLE messages ADD COLUMN recipient TEXT NOT NULL DEFAULT 'ALL'")
        if "suite" not in cols:
            conn.execute("ALTER TABLE messages ADD COLUMN suite TEXT NOT NULL DEFAULT 'AES-GCM'")
        conn.commit()
