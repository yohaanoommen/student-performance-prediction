"""SQLite schema, migrations and role-checked academic data access for EduPredict AI."""

from contextlib import contextmanager
from datetime import datetime
import shutil
import sqlite3

import pandas as pd

from src import config


class AccessDenied(PermissionError):
    """Raised when a user tries to read or write data outside their role."""


def db_path():
    # Resolved at call time so tests can point the app at a temporary database.
    from src import auth
    return auth.AUTH_DB_PATH


@contextmanager
def connect(path=None):
    connection = sqlite3.connect(path or db_path(), timeout=10)
    connection.execute("PRAGMA foreign_keys = ON")
    try:
        with connection:
            yield connection
    finally:
        connection.close()


USERS_SQL = """
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL COLLATE NOCASE UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('student', 'teacher')),
    student_id TEXT,
    full_name TEXT,
    CHECK (role = 'student' OR student_id IS NULL)
)
"""

STUDENTS_SQL = """
CREATE TABLE IF NOT EXISTS students (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_code TEXT NOT NULL COLLATE NOCASE UNIQUE,
    full_name TEXT NOT NULL,
    user_id INTEGER UNIQUE REFERENCES users(user_id) ON DELETE SET NULL,
    is_demo INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
)
"""

RECORDS_SQL = """
CREATE TABLE IF NOT EXISTS subject_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    subject TEXT NOT NULL,
    attendance REAL NOT NULL,
    study_hours REAL NOT NULL,
    previous_marks REAL NOT NULL,
    assignment_score REAL NOT NULL,
    predicted_marks REAL NOT NULL,
    performance TEXT NOT NULL,
    risk TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE (student_id, subject)
)
"""


def _now():
    return datetime.now().isoformat(timespec="seconds")


def _table_names(connection):
    return {row[0] for row in connection.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table'"
    )}


def backup_database(path=None, label="backup"):
    """Copy the database file into data/backups before a schema change."""
    source = path or db_path()
    if not source.is_file() or source.stat().st_size == 0:
        return None
    backup_dir = source.parent / "backups"
    backup_dir.mkdir(parents=True, exist_ok=True)
    target = backup_dir / f"{source.stem}_{label}_{datetime.now():%Y%m%d_%H%M%S}.db"
    shutil.copy2(source, target)
    return target


def initialize_database(path=None):
    """Create tables and migrate older databases without deleting any account."""
    path = path or db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    existed = path.is_file() and path.stat().st_size > 0
    with connect(path) as connection:
        tables = _table_names(connection)
    if existed and "students" not in tables and "users" in tables:
        backup_database(path, "pre_migration")

    with connect(path) as connection:
        connection.execute(USERS_SQL)
        columns = {row[1] for row in connection.execute("PRAGMA table_info(users)")}
        if "full_name" not in columns:
            connection.execute("ALTER TABLE users ADD COLUMN full_name TEXT")
        connection.execute(STUDENTS_SQL)
        connection.execute(RECORDS_SQL)
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_records_student ON subject_records(student_id)"
        )
        # Link any pre-existing student accounts to a student profile row.
        orphans = connection.execute(
            """
            SELECT u.user_id, u.username, u.student_id, u.full_name FROM users u
            LEFT JOIN students s ON s.user_id = u.user_id
            WHERE u.role = 'student' AND s.id IS NULL
            """
        ).fetchall()
        for user_id, username, legacy_code, full_name in orphans:
            code = (legacy_code or "").strip() or f"STU-{user_id:04d}"
            if connection.execute(
                "SELECT 1 FROM students WHERE student_code = ?", (code,)
            ).fetchone():
                code = f"STU-{user_id:04d}"
            connection.execute(
                """INSERT INTO students (student_code, full_name, user_id, is_demo, created_at)
                VALUES (?, ?, ?, 0, ?)""",
                (code, (full_name or username), user_id, _now()),
            )


# ---------------------------------------------------------------- authorization

def require_teacher(user):
    if not user or user.get("role") != "teacher":
        raise AccessDenied("Teacher access is required.")


def require_student(user):
    if not user or user.get("role") != "student":
        raise AccessDenied("Student access is required.")


# ---------------------------------------------------------------- student-scoped

def get_student_profile(user):
    """Return the logged-in student's own profile row."""
    require_student(user)
    with connect() as connection:
        row = connection.execute(
            "SELECT id, student_code, full_name, created_at FROM students WHERE user_id = ?",
            (user["user_id"],),
        ).fetchone()
    if row is None:
        return None
    return {"id": row[0], "student_code": row[1], "full_name": row[2], "created_at": row[3]}


RECORD_COLUMNS = [
    "subject", "attendance", "study_hours", "previous_marks", "assignment_score",
    "predicted_marks", "performance", "risk", "updated_at",
]


def get_my_records(user):
    """Only the logged-in student's own subject records."""
    profile = get_student_profile(user)
    if profile is None:
        return pd.DataFrame(columns=RECORD_COLUMNS)
    with connect() as connection:
        frame = pd.read_sql_query(
            f"SELECT {', '.join(RECORD_COLUMNS)} FROM subject_records WHERE student_id = ?",
            connection,
            params=(profile["id"],),
        )
    return _order_subjects(frame)


def save_my_record(user, subject, inputs, result):
    profile = get_student_profile(user)
    if profile is None:
        raise AccessDenied("No student profile is linked to this account.")
    _upsert_record(profile["id"], subject, inputs, result)


# ---------------------------------------------------------------- teacher-scoped

def get_class_records(user):
    """Every student x subject record. Teacher only."""
    require_teacher(user)
    with connect() as connection:
        frame = pd.read_sql_query(
            """
            SELECT s.id AS student_pk, s.student_code, s.full_name, s.is_demo,
                   r.subject, r.attendance, r.study_hours, r.previous_marks,
                   r.assignment_score, r.predicted_marks, r.performance, r.risk, r.updated_at
            FROM subject_records r JOIN students s ON s.id = r.student_id
            ORDER BY s.student_code, r.subject
            """,
            connection,
        )
    return _order_subjects(frame)


def get_class_roster(user):
    require_teacher(user)
    with connect() as connection:
        return pd.read_sql_query(
            """
            SELECT s.id AS student_pk, s.student_code, s.full_name, s.is_demo,
                   COUNT(r.id) AS subjects_recorded
            FROM students s LEFT JOIN subject_records r ON r.student_id = s.id
            GROUP BY s.id ORDER BY s.is_demo, s.student_code
            """,
            connection,
        )


def teacher_save_record(user, student_pk, subject, inputs, result):
    require_teacher(user)
    _upsert_record(int(student_pk), subject, inputs, result)


# ---------------------------------------------------------------- shared helpers

def _upsert_record(student_pk, subject, inputs, result):
    if subject not in config.SUBJECTS:
        raise ValueError("Unknown subject.")
    with connect() as connection:
        connection.execute(
            """
            INSERT INTO subject_records (student_id, subject, attendance, study_hours,
                previous_marks, assignment_score, predicted_marks, performance, risk, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT (student_id, subject) DO UPDATE SET
                attendance = excluded.attendance, study_hours = excluded.study_hours,
                previous_marks = excluded.previous_marks,
                assignment_score = excluded.assignment_score,
                predicted_marks = excluded.predicted_marks,
                performance = excluded.performance, risk = excluded.risk,
                updated_at = excluded.updated_at
            """,
            (
                student_pk, subject, inputs["attendance"], inputs["study_hours"],
                inputs["previous_marks"], inputs["assignment_score"],
                result["predicted_marks"], result["performance"], result["risk"], _now(),
            ),
        )


def _order_subjects(frame):
    if frame.empty:
        return frame
    order = {name: index for index, name in enumerate(config.SUBJECTS)}
    frame = frame[frame["subject"].isin(order)].copy()
    frame["_order"] = frame["subject"].map(order)
    sort_cols = (["student_code"] if "student_code" in frame else []) + ["_order"]
    return frame.sort_values(sort_cols).drop(columns="_order").reset_index(drop=True)


def demo_student_count():
    with connect() as connection:
        return connection.execute("SELECT COUNT(*) FROM students WHERE is_demo = 1").fetchone()[0]
