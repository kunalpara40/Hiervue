"""Local SQLite user authentication store with PBKDF2-HMAC-SHA256 password hashing."""

from __future__ import annotations

import hashlib
import hmac
import re
import secrets
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

AUTH_DB_PATH = Path(__file__).resolve().parent / "auth_users.db"
EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
PBKDF2_ITERATIONS = 120_000


@dataclass(frozen=True)
class AuthUser:
    """Authenticated user or one-click demo user."""

    id: int | None
    full_name: str
    email: str
    is_demo: bool = False


def _get_conn(db_path: Path = AUTH_DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    return conn


def init_auth_db(db_path: Path = AUTH_DB_PATH) -> None:
    """Create the users table if it does not already exist."""
    with _get_conn(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE COLLATE NOCASE,
                password_salt TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.commit()


def _hash_password(password: str, salt_hex: str) -> str:
    derived = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt_hex),
        PBKDF2_ITERATIONS,
    )
    return derived.hex()


def create_user(
    full_name: str,
    email: str,
    password: str,
    *,
    db_path: Path = AUTH_DB_PATH,
) -> tuple[bool, str, AuthUser | None]:
    """Validate and register a new user account."""
    init_auth_db(db_path)

    clean_name = full_name.strip()
    clean_email = email.strip().lower()

    if len(clean_name) < 2:
        return False, "Please enter your full name (at least 2 characters).", None
    if not EMAIL_RE.match(clean_email):
        return False, "Please enter a valid email address.", None
    if len(password) < 8:
        return False, "Password must be at least 8 characters long.", None

    salt_hex = secrets.token_hex(16)
    pwd_hash = _hash_password(password, salt_hex)
    now_iso = datetime.now(timezone.utc).isoformat()

    try:
        with _get_conn(db_path) as conn:
            cursor = conn.execute(
                """
                INSERT INTO users (full_name, email, password_salt, password_hash, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (clean_name, clean_email, salt_hex, pwd_hash, now_iso),
            )
            conn.commit()
            user_id = cursor.lastrowid
    except sqlite3.IntegrityError:
        return False, "An account with this email already exists. Please log in instead.", None

    return True, "Account created successfully.", AuthUser(id=user_id, full_name=clean_name, email=clean_email)


def authenticate_user(
    email: str,
    password: str,
    *,
    db_path: Path = AUTH_DB_PATH,
) -> tuple[bool, str, AuthUser | None]:
    """Verify email and password against the stored salted PBKDF2 hash."""
    init_auth_db(db_path)

    clean_email = email.strip().lower()
    if not clean_email or not password:
        return False, "Please enter both your email and password.", None

    with _get_conn(db_path) as conn:
        row = conn.execute(
            "SELECT id, full_name, email, password_salt, password_hash FROM users WHERE email = ?",
            (clean_email,),
        ).fetchone()

    if row is None:
        return False, "Invalid email or password.", None

    expected_hash = _hash_password(password, row["password_salt"])
    if not hmac.compare_digest(expected_hash, row["password_hash"]):
        return False, "Invalid email or password.", None

    return (
        True,
        "Logged in successfully.",
        AuthUser(id=int(row["id"]), full_name=str(row["full_name"]), email=str(row["email"])),
    )


def create_demo_user() -> AuthUser:
    """Return a one-click demo guest profile for HR / evaluator testing."""
    return AuthUser(
        id=None,
        full_name="HR Demo Guest",
        email="demo@ai-interviewer.local",
        is_demo=True,
    )
