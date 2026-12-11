"""Database (SQLite): students, attendance, users and settings.

Works for both the command line (main.py) and the web app (app.py).
init_db() also upgrades an older database file automatically.
"""
import sqlite3
from contextlib import closing
from datetime import datetime

import config

DEFAULT_ADMIN = ("admin", "admin123")
DEFAULT_SETTINGS = {
    "tolerance": "0.5",
    "detection_model": "hog",
    "upsample": "1",
    "low_attendance": "75",
    "live_interval_ms": "900",
}


def connect():
    conn = sqlite3.connect(config.DB_FILE)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _rows(conn, sql, params=()):
    conn.row_factory = sqlite3.Row
    return [dict(r) for r in conn.execute(sql, params).fetchall()]


def _add_column(conn, table, column, decl):
    columns = [r[1] for r in conn.execute(f"PRAGMA table_info({table})")]
    if column not in columns:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {decl}")


def today_str():
    return datetime.now().strftime("%Y-%m-%d")


def init_db():
    with closing(connect()) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS students(
                roll_no    TEXT PRIMARY KEY,
                name       TEXT NOT NULL,
                section    TEXT,
                created_at TEXT
            );
            CREATE TABLE IF NOT EXISTS attendance(
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                roll_no    TEXT NOT NULL REFERENCES students(roll_no),
                date       TEXT NOT NULL,
                time       TEXT NOT NULL,
                confidence REAL,
                source     TEXT,
                UNIQUE(roll_no, date)
            );
            CREATE TABLE IF NOT EXISTS users(
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                username      TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS settings(
                key   TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            """
        )
        # upgrade databases created by the first (command line only) version
        _add_column(conn, "students", "section", "TEXT")
        _add_column(conn, "students", "created_at", "TEXT")
        _add_column(conn, "attendance", "source", "TEXT")
        conn.commit()
    _seed_admin()


# ------------------------------------------------------------------ users
def _hash(password):
    from werkzeug.security import generate_password_hash
    return generate_password_hash(password, method="pbkdf2:sha256")


def _seed_admin():
    try:
        password_hash = _hash(DEFAULT_ADMIN[1])
    except ImportError:  # command line use without Flask installed
        return
    with closing(connect()) as conn:
        if conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
            conn.execute("INSERT INTO users(username, password_hash) VALUES (?, ?)",
                         (DEFAULT_ADMIN[0], password_hash))
            conn.commit()


def verify_user(username, password):
    from werkzeug.security import check_password_hash
    with closing(connect()) as conn:
        row = conn.execute("SELECT password_hash FROM users WHERE username = ?",
                           (username.strip(),)).fetchone()
    return bool(row and check_password_hash(row[0], password))


def set_password(username, new_password):
    with closing(connect()) as conn:
        conn.execute("UPDATE users SET password_hash = ? WHERE username = ?",
                     (_hash(new_password), username))
        conn.commit()


def is_default_password():
    return verify_user(*DEFAULT_ADMIN)


# ------------------------------------------------------------------ settings
def get_setting(key, default=None):
    with closing(connect()) as conn:
        row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    return row[0] if row else default


def set_setting(key, value):
    with closing(connect()) as conn:
        conn.execute("INSERT INTO settings(key, value) VALUES (?, ?) "
                     "ON CONFLICT(key) DO UPDATE SET value = excluded.value", (key, str(value)))
        conn.commit()


def all_settings():
    with closing(connect()) as conn:
        stored = dict(conn.execute("SELECT key, value FROM settings").fetchall())
    return {**DEFAULT_SETTINGS, **{k: v for k, v in stored.items() if k in DEFAULT_SETTINGS}}


# ------------------------------------------------------------------ students
def add_student(roll_no, name, section=None):
    """Create a student, or refresh the name of an existing one (keeps attendance)."""
    with closing(connect()) as conn:
        conn.execute(
            """INSERT INTO students(roll_no, name, section, created_at) VALUES (?, ?, ?, ?)
               ON CONFLICT(roll_no) DO UPDATE SET name = excluded.name""",
            (roll_no, name, section or "", datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
        )
        conn.commit()


def get_students():
    """Return {roll_no: name}."""
    with closing(connect()) as conn:
        return dict(conn.execute("SELECT roll_no, name FROM students ORDER BY roll_no").fetchall())


def list_students():
    with closing(connect()) as conn:
        return _rows(conn, "SELECT roll_no, name, COALESCE(section, '') AS section, created_at "
                           "FROM students ORDER BY roll_no")


def get_student(roll_no):
    with closing(connect()) as conn:
        rows = _rows(conn, "SELECT roll_no, name, COALESCE(section, '') AS section, created_at "
                           "FROM students WHERE roll_no = ?", (roll_no,))
    return rows[0] if rows else None


def update_student(roll_no, name, section):
    with closing(connect()) as conn:
        conn.execute("UPDATE students SET name = ?, section = ? WHERE roll_no = ?",
                     (name, section or "", roll_no))
        conn.commit()


def delete_student(roll_no):
    with closing(connect()) as conn:
        conn.execute("DELETE FROM attendance WHERE roll_no = ?", (roll_no,))
        conn.execute("DELETE FROM students WHERE roll_no = ?", (roll_no,))
        conn.commit()


# ------------------------------------------------------------------ attendance
def mark_present(roll_no, confidence=None, when=None, source=None):
    """Mark a student present. Returns True if newly marked, False if already marked that day."""
    when = when or datetime.now()
    with closing(connect()) as conn:
        try:
            cur = conn.execute(
                "INSERT OR IGNORE INTO attendance(roll_no, date, time, confidence, source) "
                "VALUES (?, ?, ?, ?, ?)",
                (roll_no, when.strftime("%Y-%m-%d"), when.strftime("%H:%M:%S"), confidence, source),
            )
        except sqlite3.IntegrityError:
            return False  # roll number is not an enrolled student
        conn.commit()
        return cur.rowcount == 1


def set_attendance(roll_no, date, present, source="manual"):
    """Manual override from the attendance sheet. Returns True if something changed."""
    with closing(connect()) as conn:
        if present:
            try:
                cur = conn.execute(
                    "INSERT OR IGNORE INTO attendance(roll_no, date, time, confidence, source) "
                    "VALUES (?, ?, ?, NULL, ?)",
                    (roll_no, date, datetime.now().strftime("%H:%M:%S"), source),
                )
            except sqlite3.IntegrityError:
                return False
        else:
            cur = conn.execute("DELETE FROM attendance WHERE roll_no = ? AND date = ?", (roll_no, date))
        conn.commit()
        return cur.rowcount == 1


def present_on(date):
    with closing(connect()) as conn:
        return conn.execute(
            """SELECT s.roll_no, s.name, a.time, a.confidence
               FROM attendance a JOIN students s ON s.roll_no = a.roll_no
               WHERE a.date = ? ORDER BY s.roll_no""",
            (date,),
        ).fetchall()


def absent_on(date):
    with closing(connect()) as conn:
        return conn.execute(
            """SELECT roll_no, name FROM students
               WHERE roll_no NOT IN (SELECT roll_no FROM attendance WHERE date = ?)
               ORDER BY roll_no""",
            (date,),
        ).fetchall()


def day_sheet(date):
    """Every student with present/absent status for one date."""
    with closing(connect()) as conn:
        return _rows(
            conn,
            """SELECT s.roll_no, s.name, COALESCE(s.section, '') AS section,
                      a.time, a.confidence, a.source, (a.id IS NOT NULL) AS present
               FROM students s LEFT JOIN attendance a ON a.roll_no = s.roll_no AND a.date = ?
               ORDER BY s.roll_no""",
            (date,),
        )


def attendance_records(date_from=None, date_to=None, roll_no=None, limit=1000):
    sql = """SELECT a.date, a.time, s.roll_no, s.name, a.confidence, a.source
             FROM attendance a JOIN students s ON s.roll_no = a.roll_no
             WHERE a.date >= ? AND a.date <= ?"""
    params = [date_from or "0000-00-00", date_to or "9999-12-31"]
    if roll_no:
        sql += " AND a.roll_no = ?"
        params.append(roll_no)
    sql += " ORDER BY a.date DESC, s.roll_no LIMIT ?"
    params.append(limit)
    with closing(connect()) as conn:
        return _rows(conn, sql, params)


def recent_activity(limit=8):
    with closing(connect()) as conn:
        return _rows(
            conn,
            """SELECT a.date, a.time, s.roll_no, s.name, a.source, a.confidence
               FROM attendance a JOIN students s ON s.roll_no = a.roll_no
               ORDER BY a.id DESC LIMIT ?""",
            (limit,),
        )


def daily_counts(limit=7):
    """Present count for the last `limit` class days, oldest first."""
    with closing(connect()) as conn:
        rows = conn.execute(
            "SELECT date, COUNT(*) FROM attendance GROUP BY date ORDER BY date DESC LIMIT ?", (limit,)
        ).fetchall()
    return list(reversed(rows))


def summary_range(date_from=None, date_to=None):
    """Return (class_days, [{roll_no, name, section, days, percent}, ...])."""
    lo, hi = date_from or "0000-00-00", date_to or "9999-12-31"
    with closing(connect()) as conn:
        total_days = conn.execute(
            "SELECT COUNT(DISTINCT date) FROM attendance WHERE date >= ? AND date <= ?", (lo, hi)
        ).fetchone()[0]
        rows = _rows(
            conn,
            """SELECT s.roll_no, s.name, COALESCE(s.section, '') AS section, COUNT(a.id) AS days
               FROM students s
               LEFT JOIN attendance a ON a.roll_no = s.roll_no AND a.date >= ? AND a.date <= ?
               GROUP BY s.roll_no, s.name ORDER BY s.roll_no""",
            (lo, hi),
        )
    for r in rows:
        r["percent"] = round(r["days"] / total_days * 100, 1) if total_days else 0.0
    return total_days, rows


def student_history(roll_no):
    with closing(connect()) as conn:
        return _rows(
            conn,
            "SELECT date, time, confidence, source FROM attendance WHERE roll_no = ? ORDER BY date DESC",
            (roll_no,),
        )


def reset_attendance():
    with closing(connect()) as conn:
        conn.execute("DELETE FROM attendance")
        conn.commit()


# ------------------------------------------------------------------ used by the command line reports
def summary():
    """Return (total_class_days, [(roll_no, name, days_present), ...])."""
    total_days, rows = summary_range()
    return total_days, [(r["roll_no"], r["name"], r["days"]) for r in rows]


def all_records():
    with closing(connect()) as conn:
        return conn.execute(
            """SELECT a.date, s.roll_no, s.name, a.time
               FROM attendance a JOIN students s ON s.roll_no = a.roll_no
               ORDER BY a.date, s.roll_no"""
        ).fetchall()
