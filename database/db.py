import os
import sqlite3
from pathlib import Path

DEFAULT_DB = os.getenv("HOSPITAL_DB_PATH", "clinic.db")

def get_connection(db_path=None):
    path = db_path or DEFAULT_DB
    conn = sqlite3.connect(path, timeout=15, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 15000")
    return conn

def initialize_database(db_path=None):
    schema_path = Path(__file__).with_name("schema.sql")
    with get_connection(db_path) as conn:
        conn.executescript(schema_path.read_text(encoding="utf-8"))
        conn.commit()
