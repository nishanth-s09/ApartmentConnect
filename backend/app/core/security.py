"""Password hashing (Argon2id), CSPRNG tokens, and HTTP security headers."""
from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import datetime, timezone

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError
from flask import Response, current_app

COMMON_WEAK_PASSWORDS = {
    "password123",
    "password1234",
    "1234567890",
    "qwerty12345",
    "admin12345",
    "letmein123",
    "apartment123",
    "welcome123",
}


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def get_password_hasher() -> PasswordHasher:
    return PasswordHasher(
        time_cost=current_app.config.get("ARGON2_TIME_COST", 2),
        memory_cost=current_app.config.get("ARGON2_MEMORY_COST", 19456),
        parallelism=current_app.config.get("ARGON2_PARALLELISM", 1),
    )


def hash_password(raw_password: str) -> str:
    return get_password_hasher().hash(raw_password)


def verify_password(raw_password: str, password_hash: str) -> bool:
    try:
        return get_password_hasher().verify(password_hash, raw_password)
    except (VerifyMismatchError, InvalidHashError):
        return False


def dummy_verify_password(raw_password: str) -> None:
    """Constant-ish timing guard when a user email is not found."""
    ph = get_password_hasher()
    dummy_hash = current_app.extensions.get("dummy_pw_hash")
    if not dummy_hash:
        dummy_hash = ph.hash("dummy-timing-guard-not-usable")
        current_app.extensions["dummy_pw_hash"] = dummy_hash
    try:
        ph.verify(dummy_hash, raw_password)
    except (VerifyMismatchError, InvalidHashError):
        pass


def validate_password_strength(raw_password: str) -> str | None:
    if len(raw_password) < 10:
        return "Password must be at least 10 characters long."
    if raw_password.lower() in COMMON_WEAK_PASSWORDS:
        return "This password is too common. Please choose a stronger one."
    if raw_password.isdigit() or raw_password.isalpha():
        return "Password must include both letters and numbers or symbols."
    return None


def generate_token(num_bytes: int = 32) -> str:
    return secrets.token_urlsafe(num_bytes)


def hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def constant_time_equals(a: str | None, b: str | None) -> bool:
    if not a or not b:
        return False
    return hmac.compare_digest(a.encode("utf-8"), b.encode("utf-8"))


def apply_security_headers(response: Response) -> Response:
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault(
        "Permissions-Policy", "camera=(), microphone=(), geolocation=()"
    )
    response.headers.setdefault(
        "Content-Security-Policy",
        "default-src 'self'; "
        "script-src 'self' 'unsafe-inline'; "
        "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
        "font-src 'self' https://fonts.gstatic.com data:; "
        "img-src 'self' data: blob:; "
        "connect-src 'self'; "
        "worker-src 'self' blob:; "
        "frame-ancestors 'none'; "
        "base-uri 'self'; "
        "form-action 'self';",
    )
    if current_app.config.get("SESSION_COOKIE_SECURE"):
        response.headers.setdefault(
            "Strict-Transport-Security", "max-age=31536000; includeSubDomains"
        )
    return response
