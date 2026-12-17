"""Local SQLite authentication helpers for the EduPredict demonstration app."""

import base64
import binascii
from contextlib import contextmanager
import hashlib
import hmac
import os
from pathlib import Path
import re
import secrets
import sqlite3


PROJECT_ROOT = Path(__file__).resolve().parents[1]
from src import config  # noqa: E402

AUTH_DB_PATH = config.DB_PATH
SESSION_KEY_PATH = Path(
    os.environ.get(
        "EDUPREDICT_SESSION_KEY_PATH",
        PROJECT_ROOT / ".streamlit" / "auth_session.key",
    )
).expanduser().resolve()
PASSWORD_ITERATIONS = 600_000
PASSWORD_SALT_BYTES = 16
PASSWORD_HASH_BYTES = 32
SESSION_KEY_BYTES = 32


class AuthenticationStoreError(RuntimeError):
    """Raised when the local authentication database or signing key is unavailable."""


def _encode_bytes(value):
    return base64.urlsafe_b64encode(value).decode("ascii").rstrip("=")


def _decode_bytes(value):
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def hash_password(password):
    """Hash a password with a fresh random salt using PBKDF2-HMAC-SHA256."""
    if not isinstance(password, str) or not password:
        raise ValueError("Password must not be empty.")
    salt = secrets.token_bytes(PASSWORD_SALT_BYTES)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        PASSWORD_ITERATIONS,
        dklen=PASSWORD_HASH_BYTES,
    )
    return f"pbkdf2_sha256${PASSWORD_ITERATIONS}${_encode_bytes(salt)}${_encode_bytes(digest)}"


def _burn_password_work(password):
    candidate = password if isinstance(password, str) else ""
    hashlib.pbkdf2_hmac(
        "sha256",
        candidate.encode("utf-8"),
        b"\x00" * PASSWORD_SALT_BYTES,
        PASSWORD_ITERATIONS,
        dklen=PASSWORD_HASH_BYTES,
    )
    return False


def verify_password(password, encoded_hash):
    """Verify a password without storing or returning the plaintext value."""
    try:
        algorithm, iteration_text, salt_text, digest_text = encoded_hash.split("$")
        iterations = int(iteration_text)
        salt = _decode_bytes(salt_text)
        expected_digest = _decode_bytes(digest_text)
        if (
            algorithm != "pbkdf2_sha256"
            or not 100_000 <= iterations <= 2_000_000
            or len(salt) < PASSWORD_SALT_BYTES
            or len(expected_digest) != PASSWORD_HASH_BYTES
            or not isinstance(password, str)
        ):
            return _burn_password_work(password)
        actual_digest = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt,
            iterations,
            dklen=PASSWORD_HASH_BYTES,
        )
        return hmac.compare_digest(actual_digest, expected_digest)
    except (AttributeError, TypeError, ValueError):
        return _burn_password_work(password)


def initialize_auth_database():
    """Create or safely migrate the local database without replacing accounts."""
    from src import database
    try:
        database.initialize_database(AUTH_DB_PATH)
    except (sqlite3.Error, OSError) as error:
        raise AuthenticationStoreError("Could not initialize the local account database.") from error


def ensure_session_key():
    """Create a local signing key once; never replace an existing key silently."""
    SESSION_KEY_PATH.parent.mkdir(parents=True, exist_ok=True)
    try:
        with SESSION_KEY_PATH.open("xb") as key_file:
            key_file.write(secrets.token_bytes(SESSION_KEY_BYTES))
    except FileExistsError:
        pass
    _load_session_key()


def _load_session_key():
    try:
        key = SESSION_KEY_PATH.read_bytes()
    except OSError as error:
        raise AuthenticationStoreError(
            "The local session-signing key is unavailable. Check local file permissions."
        ) from error
    if len(key) != SESSION_KEY_BYTES:
        raise AuthenticationStoreError(
            "The local session-signing key is invalid. Remove it only if no sessions need it."
        )
    return key


def _validated_username(username):
    normalized_username = username.strip().casefold() if isinstance(username, str) else ""
    if not re.fullmatch(r"[a-z0-9_.-]{3,80}", normalized_username):
        raise ValueError(
            "Username must be 3 to 80 characters and use only letters, numbers, dots, "
            "underscores, or hyphens."
        )
    return normalized_username


def _validate_account_password(password):
    if not isinstance(password, str) or not 12 <= len(password) <= 256:
        raise ValueError("Password must be 12 to 256 characters long.")


def validate_student_password(password):
    """Student passwords: 8-256 characters with at least one letter and one number."""
    if not isinstance(password, str) or not 8 <= len(password) <= 256:
        raise ValueError("Password must be 8 to 256 characters long.")
    if not re.search(r"[A-Za-z]", password) or not re.search(r"[0-9]", password):
        raise ValueError("Password must contain at least one letter and one number.")


def _validated_roll_number(roll_number):
    code = roll_number.strip().upper() if isinstance(roll_number, str) else ""
    if not re.fullmatch(r"[A-Z0-9][A-Z0-9/_-]{1,23}", code):
        raise ValueError(
            "Student ID must be 2 to 24 characters: letters, numbers, '-', '_' or '/'."
        )
    if code.startswith(config.DEMO_ID_PREFIX):
        raise ValueError("Student IDs starting with DEMO- are reserved for demonstration data.")
    return code


def create_student_account(full_name, username, password, roll_number=None):
    """Create a student account only; public registration cannot assign other roles."""
    normalized_name = full_name.strip() if isinstance(full_name, str) else ""
    if not normalized_name or len(normalized_name) > 100:
        raise ValueError("Full name must be 1 to 100 characters long.")
    normalized_username = _validated_username(username)
    validate_student_password(password)
    code = _validated_roll_number(roll_number) if roll_number is not None else None
    password_hash = hash_password(password)
    try:
        with _connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            if connection.execute(
                "SELECT 1 FROM users WHERE username = ?", (normalized_username,)
            ).fetchone():
                raise ValueError("That username is already taken.")
            if code and connection.execute(
                "SELECT 1 FROM students WHERE student_code = ?", (code,)
            ).fetchone():
                raise ValueError("That Student ID / Roll Number is already registered.")
            cursor = connection.execute(
                """
                INSERT INTO users (username, password_hash, role, student_id, full_name)
                VALUES (?, ?, 'student', ?, ?)
                """,
                (normalized_username, password_hash, code, normalized_name),
            )
            user_id = cursor.lastrowid
            connection.execute(
                """INSERT INTO students (student_code, full_name, user_id, is_demo, created_at)
                VALUES (?, ?, ?, 0, datetime('now', 'localtime'))""",
                (code or f"STU-{user_id:04d}", normalized_name, user_id),
            )
            return _public_user(
                (user_id, normalized_username, "student", code, normalized_name)
            )
    except sqlite3.IntegrityError as error:
        raise ValueError("That username or Student ID is already registered.") from error
    except sqlite3.Error as error:
        raise AuthenticationStoreError("Could not create the student account.") from error


def create_teacher_account_if_missing(username, password):
    """Create one configured teacher account without changing existing users."""
    normalized_username = _validated_username(username)
    _validate_account_password(password)
    try:
        with _connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            existing = connection.execute(
                "SELECT role FROM users WHERE username = ?", (normalized_username,)
            ).fetchone()
            if existing:
                if existing[0] == "teacher":
                    return False
                raise ValueError("That username already belongs to a student account.")
            if connection.execute(
                "SELECT 1 FROM users WHERE role = 'teacher' LIMIT 1"
            ).fetchone():
                raise ValueError(
                    "A teacher account already exists; no accounts or passwords were changed."
                )
            connection.execute(
                """
                INSERT INTO users (username, password_hash, role, student_id, full_name)
                VALUES (?, ?, 'teacher', NULL, NULL)
                """,
                (normalized_username, hash_password(password)),
            )
        return True
    except sqlite3.IntegrityError as error:
        raise ValueError("That username is already taken.") from error
    except sqlite3.Error as error:
        raise AuthenticationStoreError("Could not create the teacher account.") from error


@contextmanager
def _connect():
    if not AUTH_DB_PATH.is_file():
        raise AuthenticationStoreError(
            "Local accounts are not initialized."
        )
    try:
        connection = sqlite3.connect(AUTH_DB_PATH, timeout=5)
        connection.execute("PRAGMA foreign_keys = ON")
    except sqlite3.Error as error:
        raise AuthenticationStoreError("Could not open the local account database.") from error
    try:
        with connection:
            yield connection
    finally:
        connection.close()


def _public_user(row):
    if row is None:
        return None
    user_id, username, role, student_id, full_name = row
    if role not in {"student", "teacher"} or (role == "teacher" and student_id is not None):
        return None
    return {
        "user_id": int(user_id),
        "username": username,
        "role": role,
        "student_id": student_id,
        "full_name": full_name,
    }


def authenticate_user(username, password, expected_role=None):
    """Return a database-backed user profile only after password verification.

    When expected_role is given ("student" or "teacher"), accounts of any other role
    are rejected here in the backend, not just hidden in the interface.
    """
    normalized_username = username.strip().casefold() if isinstance(username, str) else ""
    if not normalized_username or not isinstance(password, str):
        _burn_password_work(password)
        return None
    try:
        with _connect() as connection:
            row = connection.execute(
                """
                SELECT user_id, username, password_hash, role, student_id, full_name
                FROM users WHERE username = ?
                """,
                (normalized_username,),
            ).fetchone()
    except sqlite3.Error as error:
        raise AuthenticationStoreError("Could not read the local account database.") from error
    if row is None:
        _burn_password_work(password)
        return None
    if not verify_password(password, row[2]):
        return None
    if expected_role is not None and row[3] != expected_role:
        return None
    return _public_user((row[0], row[1], row[3], row[4], row[5]))


def issue_session_ticket(user_id):
    """Sign an opaque user ID so session-state role edits cannot grant access."""
    try:
        payload = str(int(user_id)).encode("ascii")
    except (TypeError, ValueError) as error:
        raise ValueError("A valid user ID is required.") from error
    if int(user_id) < 1:
        raise ValueError("A valid user ID is required.")
    signature = hmac.new(_load_session_key(), payload, hashlib.sha256).digest()
    return f"{_encode_bytes(payload)}.{_encode_bytes(signature)}"


def resolve_session_ticket(ticket):
    """Verify a session ticket and reload the user's current role from SQLite."""
    if not isinstance(ticket, str) or len(ticket) > 256 or ticket.count(".") != 1:
        return None
    payload_text, signature_text = ticket.split(".", 1)
    try:
        payload = _decode_bytes(payload_text)
        signature = _decode_bytes(signature_text)
        expected = hmac.new(_load_session_key(), payload, hashlib.sha256).digest()
        if not hmac.compare_digest(signature, expected):
            return None
        user_id_text = payload.decode("ascii")
        user_id = int(user_id_text)
        if user_id < 1 or str(user_id) != user_id_text:
            return None
    except AuthenticationStoreError:
        raise
    except (binascii.Error, UnicodeError, TypeError, ValueError):
        return None

    try:
        with _connect() as connection:
            row = connection.execute(
                """
                SELECT user_id, username, role, student_id, full_name
                FROM users WHERE user_id = ?
                """,
                (user_id,),
            ).fetchone()
    except sqlite3.Error as error:
        raise AuthenticationStoreError("Could not read the local account database.") from error
    return _public_user(row)
