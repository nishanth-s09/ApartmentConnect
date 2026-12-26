"""Database-independent unit & security tests (always run even without PG creds)."""
from __future__ import annotations

import os

os.environ.setdefault("FLASK_ENV", "testing")

from app import create_app
from app.core.money import format_inr_from_paise
from app.core.security import (
    hash_password,
    hash_token,
    validate_password_strength,
    verify_password,
)


def test_argon2id_hashing_and_policy():
    app = create_app("testing")
    with app.app_context():
        hashed = hash_password("StrongPass#2026")
        assert verify_password("StrongPass#2026", hashed)
        assert not verify_password("WrongPass#2026", hashed)
    assert validate_password_strength("short") is not None
    assert validate_password_strength("123456789012") is not None
    assert validate_password_strength("ValidPass#2026") is None


def test_token_hash_is_sha256_hex():
    digest = hash_token("opaque-token")
    assert len(digest) == 64
    assert digest != "opaque-token"


def test_integer_paise_formatting():
    assert format_inr_from_paise(200000) == "₹2,000"
    assert format_inr_from_paise(10000) == "₹100"
    assert format_inr_from_paise(10050) == "₹100.50"
    assert format_inr_from_paise(-5000) == "-₹50"


def test_csrf_headers_and_unauth_guards():
    app = create_app("testing")
    client = app.test_client()

    # Pre-auth CSRF token issued with security headers
    csrf_resp = client.get("/api/v1/auth/csrf")
    assert csrf_resp.status_code == 200
    assert "csrf_token" in csrf_resp.get_json()
    assert csrf_resp.headers.get("X-Content-Type-Options") == "nosniff"
    assert csrf_resp.headers.get("X-Frame-Options") == "DENY"
    assert "Content-Security-Policy" in csrf_resp.headers

    # Missing CSRF rejected on mutation
    bad = client.post("/api/v1/auth/login", json={"email": "a@example.com", "password": "x"})
    assert bad.status_code == 403
    assert bad.get_json()["error"]["code"] == "CSRF_MISSING"

    # Protected routes return 401 when unauthenticated
    for path in (
        "/api/v1/auth/me",
        "/api/v1/users",
        "/api/v1/audit-logs",
        "/api/v1/login-history",
        "/api/v1/settings",
        "/api/v1/flats",
        "/api/v1/notifications",
        "/api/v1/analytics/overview",
        "/api/v1/contact-inquiries",
    ):
        assert client.get(path).status_code == 401

    # Unknown API route returns JSON 404 (not SPA HTML)
    nf = client.get("/api/v1/unknown-endpoint")
    assert nf.status_code == 404
    assert nf.is_json

    # SPA fallback serves built frontend index.html for client routes
    spa = client.get("/login")
    assert spa.status_code == 200
    assert b"ApartmentConnect" in spa.data
