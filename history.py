"""Το ιστορικό προπονήσεων σε SQLite. Μένει τοπικά στον υπολογιστή (το αρχείο .db είναι στο .gitignore).

Ένας χρήστης, χωρίς login (όπως στο scope).
"""
import os
import sqlite3
from pathlib import Path

DEFAULT_DB = str(Path(__file__).parent / "data" / "fitbuddy.db")


def db_path():
    return os.getenv("FITBUDDY_DB", DEFAULT_DB)


def _connect():
    path = Path(db_path())
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute(
        "CREATE TABLE IF NOT EXISTS sets ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, day TEXT NOT NULL, exercise TEXT NOT NULL, "
        "sets INTEGER, reps INTEGER, weight_kg REAL, rpe INTEGER)"
    )
    return conn


def save_entries(day, entries):
    """Αποθηκεύει λίστα από dict (name, sets, reps, weight_kg, rpe) για την ημέρα `day` (YYYY-MM-DD)."""
    conn = _connect()
    try:
        with conn:
            for e in entries:
                conn.execute(
                    "INSERT INTO sets (day, exercise, sets, reps, weight_kg, rpe) VALUES (?, ?, ?, ?, ?, ?)",
                    (day, e["name"], e.get("sets"), e.get("reps"), e.get("weight_kg"), e.get("rpe")),
                )
    finally:
        conn.close()
    return len(entries)


def get_history(exercise, limit=5):
    """Οι τελευταίες καταγραφές μιας άσκησης, από τη νεότερη."""
    conn = _connect()
    try:
        rows = conn.execute(
            "SELECT day AS date, exercise, sets, reps, weight_kg, rpe FROM sets "
            "WHERE exercise = ? ORDER BY day DESC, id DESC LIMIT ?",
            (exercise, limit),
        ).fetchall()
    finally:
        conn.close()
    return [dict(r) for r in rows]


def all_entries(limit=50):
    """Όλες οι καταγραφές, από τη νεότερη (για έλεγχο της βάσης)."""
    conn = _connect()
    try:
        rows = conn.execute(
            "SELECT id, day, exercise, sets, reps, weight_kg, rpe FROM sets ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
    finally:
        conn.close()
    return [dict(r) for r in rows]


def last_entry(exercise):
    rows = get_history(exercise, limit=1)
    return rows[0] if rows else None
