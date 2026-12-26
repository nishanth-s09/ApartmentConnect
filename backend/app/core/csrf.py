"""Synchronizer-token & pre-auth signed double-submit CSRF protection."""
from __future__ import annotations

from flask import Response, current_app, g, request
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from app.core.security import constant_time_equals, generate_token, hash_token
from app.errors import AppError

MUTATING_METHODS = {"POST", "PUT", "PATCH", "DELETE"}
CSRF_EXEMPT_PREFIXES = ("/api/v1/webhooks/",)


def _serializer() -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt="ac-csrf-v1")


def issue_preauth_csrf_token() -> tuple[str, str]:
    raw = generate_token(24)
    signed = _serializer().dumps(raw)
    return raw, signed


def attach_preauth_csrf_cookie(response: Response, signed_value: str) -> None:
    response.set_cookie(
        current_app.config["CSRF_COOKIE_NAME"],
        signed_value,
        httponly=True,
        samesite=current_app.config["SESSION_COOKIE_SAMESITE"],
        secure=current_app.config["SESSION_COOKIE_SECURE"],
        max_age=3600,
        path="/",
    )


def validate_csrf() -> None:
    """Validate X-CSRF-Token on every mutating /api/v1 request."""
    if request.method not in MUTATING_METHODS:
        return
    if not request.path.startswith("/api/v1/"):
        return
    if any(request.path.startswith(prefix) for prefix in CSRF_EXEMPT_PREFIXES):
        return

    header_token = request.headers.get("X-CSRF-Token", "").strip()
    if not header_token:
        raise AppError(
            "Missing CSRF token. Please refresh the page and try again.",
            "CSRF_MISSING",
            403,
        )

    active_session = getattr(g, "user_session", None)
    if active_session is not None:
        if not constant_time_equals(hash_token(header_token), active_session.csrf_token_hash):
            raise AppError(
                "Invalid CSRF token. Please refresh the page and try again.",
                "CSRF_INVALID",
                403,
            )
        return

    # Pre-auth double-submit validation
    signed_cookie = request.cookies.get(current_app.config["CSRF_COOKIE_NAME"], "")
    if not signed_cookie:
        raise AppError(
            "Missing CSRF verification cookie. Please reload and try again.",
            "CSRF_INVALID",
            403,
        )
    try:
        expected = _serializer().loads(signed_cookie, max_age=3600)
    except (BadSignature, SignatureExpired):
        raise AppError(
            "CSRF token expired. Please reload and try again.",
            "CSRF_EXPIRED",
            403,
        )
    if not constant_time_equals(header_token, expected):
        raise AppError("Invalid CSRF token.", "CSRF_INVALID", 403)
