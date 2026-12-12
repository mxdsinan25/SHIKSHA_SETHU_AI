"""End-user authentication, registration, and password recovery helpers."""

from __future__ import annotations

import hashlib
import hmac
import secrets
import sqlite3
from pathlib import Path

from src.database import (
    DEFAULT_DB_PATH,
    create_user_record,
    find_user_by_identifier,
    update_user_password,
)

SECURITY_QUESTIONS = [
    "What is your favorite school subject?",
    "What city or town were you born in?",
    "What was the name of your first school?",
    "What is your favorite book or teacher's name?",
]

_PBKDF2_ITERATIONS = 120_000


class AuthError(ValueError):
    """Raised when registration, login, or password recovery validation fails."""


def hash_secret(secret: str) -> str:
    """Hash a password or security answer using PBKDF2-HMAC-SHA256 with random salt."""
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        secret.encode("utf-8"),
        salt.encode("utf-8"),
        _PBKDF2_ITERATIONS,
    ).hex()
    return f"{salt}${digest}"


def verify_secret(secret: str, stored_hash: str) -> bool:
    """Verify a plaintext password or answer against a stored salted PBKDF2 hash."""
    if "$" not in stored_hash:
        return False
    salt, expected_digest = stored_hash.split("$", 1)
    candidate_digest = hashlib.pbkdf2_hmac(
        "sha256",
        secret.encode("utf-8"),
        salt.encode("utf-8"),
        _PBKDF2_ITERATIONS,
    ).hex()
    return hmac.compare_digest(candidate_digest, expected_digest)


def register_user(
    *,
    full_name: str,
    username: str,
    password: str,
    security_question: str,
    security_answer: str,
    db_path: Path = DEFAULT_DB_PATH,
) -> dict[str, object]:
    """Validate and create a new end-user account."""
    clean_name = full_name.strip()
    clean_user = username.strip().lower()
    clean_answer = security_answer.strip().lower()

    if len(clean_name) < 2:
        raise AuthError("Please enter your full name (at least 2 characters).")
    if len(clean_user) < 3 or " " in clean_user:
        raise AuthError("Username must be at least 3 characters with no spaces.")
    if len(password) < 6:
        raise AuthError("Password must be at least 6 characters long.")
    if len(clean_answer) < 2:
        raise AuthError("Please provide a security answer for password recovery.")

    try:
        user_id = create_user_record(
            full_name=clean_name,
            username=clean_user,
            password_hash=hash_secret(password),
            security_question=security_question,
            security_answer_hash=hash_secret(clean_answer),
            db_path=db_path,
        )
    except sqlite3.IntegrityError as exc:
        raise AuthError(f"Username '{clean_user}' is already registered.") from exc

    return {
        "id": user_id,
        "full_name": clean_name,
        "username": clean_user,
    }


def authenticate_user(
    identifier: str,
    password: str,
    db_path: Path = DEFAULT_DB_PATH,
) -> dict[str, object]:
    """Authenticate an end-user by username or full name + password."""
    user = find_user_by_identifier(identifier, db_path=db_path)
    if user is None or not verify_secret(password, str(user["password_hash"])):
        raise AuthError("Invalid name/username or password.")

    return {
        "id": int(user["id"]),
        "full_name": str(user["full_name"]),
        "username": str(user["username"]),
    }


def get_recovery_question(
    identifier: str,
    db_path: Path = DEFAULT_DB_PATH,
) -> str:
    """Return the registered security question for an account."""
    user = find_user_by_identifier(identifier, db_path=db_path)
    if user is None:
        raise AuthError("No account found with that name or username.")
    return str(user["security_question"])


def reset_password_with_answer(
    *,
    identifier: str,
    security_answer: str,
    new_password: str,
    db_path: Path = DEFAULT_DB_PATH,
) -> str:
    """Verify the security answer and set a new password."""
    user = find_user_by_identifier(identifier, db_path=db_path)
    if user is None:
        raise AuthError("No account found with that name or username.")
    if len(new_password) < 6:
        raise AuthError("New password must be at least 6 characters long.")

    cleaned_answer = security_answer.strip().lower()
    if not verify_secret(cleaned_answer, str(user["security_answer_hash"])):
        raise AuthError("Security answer does not match our records.")

    update_user_password(int(user["id"]), hash_secret(new_password), db_path=db_path)
    return str(user["username"])
