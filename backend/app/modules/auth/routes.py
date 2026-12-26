"""Auth & Profile REST routes under /api/v1."""
from __future__ import annotations

from flask import Blueprint, current_app, g, jsonify, make_response, request

from app.core.authz import require_auth
from app.core.csrf import attach_preauth_csrf_cookie, issue_preauth_csrf_token
from app.core.security import generate_token, hash_token, utcnow
from app.extensions import db, limiter
from app.modules.auth.schemas import (
    ChangePasswordSchema,
    LoginSchema,
    PasswordResetConfirmSchema,
    PasswordResetRequestSchema,
    ProfileUpdateSchema,
    RegisterSchema,
)
from app.modules.auth.service import (
    ROLE_REDIRECTS,
    authenticate_and_create_session,
    change_own_password,
    confirm_password_reset,
    register_resident,
    request_password_reset,
    serialize_user,
    update_own_profile,
)

auth_bp = Blueprint("auth", __name__, url_prefix="/api/v1")


def _rotate_session_csrf(session_row) -> str:
    raw_csrf = generate_token(24)
    session_row.csrf_token_hash = hash_token(raw_csrf)
    db.session.commit()
    return raw_csrf


@auth_bp.get("/auth/csrf")
def get_csrf():
    if g.user_session is not None:
        raw_csrf = _rotate_session_csrf(g.user_session)
        return jsonify({"csrf_token": raw_csrf, "authenticated": True})

    raw_csrf, signed = issue_preauth_csrf_token()
    resp = make_response(jsonify({"csrf_token": raw_csrf, "authenticated": False}))
    attach_preauth_csrf_cookie(resp, signed)
    return resp


@auth_bp.post("/auth/register")
@limiter.limit("5 per hour")
def register():
    payload = RegisterSchema().load(request.get_json(silent=True) or {})
    user = register_resident(payload)
    return (
        jsonify(
            {
                "message": "Registration received. Your account is pending Management approval.",
                "user": serialize_user(user),
            }
        ),
        201,
    )


@auth_bp.post("/auth/login")
@limiter.limit("15 per 15 minutes")
def login():
    payload = LoginSchema().load(request.get_json(silent=True) or {})
    user, raw_session_token, raw_csrf_token, max_age = authenticate_and_create_session(
        payload["email"], payload["password"]
    )
    resp = make_response(
        jsonify(
            {
                "user": serialize_user(user, include_flats=True),
                "csrf_token": raw_csrf_token,
                "redirect_path": ROLE_REDIRECTS[user.role],
            }
        )
    )
    resp.set_cookie(
        current_app.config["SESSION_COOKIE_NAME"],
        raw_session_token,
        httponly=True,
        samesite=current_app.config["SESSION_COOKIE_SAMESITE"],
        secure=current_app.config["SESSION_COOKIE_SECURE"],
        max_age=max_age,
        path="/",
    )
    # Clear pre-auth CSRF cookie once authenticated
    resp.delete_cookie(current_app.config["CSRF_COOKIE_NAME"], path="/")
    return resp


@auth_bp.post("/auth/logout")
@require_auth
def logout():
    if g.user_session is not None:
        g.user_session.revoked_at = utcnow()
        db.session.commit()
    resp = make_response(jsonify({"message": "Signed out successfully."}))
    resp.delete_cookie(current_app.config["SESSION_COOKIE_NAME"], path="/")
    return resp


@auth_bp.get("/auth/me")
@require_auth
def me():
    # Return a fresh session CSRF token synced to the active session
    csrf_token = _rotate_session_csrf(g.user_session)
    return jsonify(
        {
            "user": serialize_user(g.current_user, include_flats=True),
            "csrf_token": csrf_token,
            "redirect_path": ROLE_REDIRECTS[g.current_user.role],
            "enabled_phase": current_app.config["ENABLED_PHASE"],
            "app_timezone": current_app.config["APP_TIMEZONE"],
            "razorpay_mode": current_app.config["RAZORPAY_MODE"],
        }
    )


@auth_bp.post("/auth/password-reset/request")
@limiter.limit("10 per hour")
def password_reset_request():
    payload = PasswordResetRequestSchema().load(request.get_json(silent=True) or {})
    request_password_reset(payload["email"])
    return jsonify(
        {
            "message": "If an active account exists for that email, a single-use reset link has been sent."
        }
    )


@auth_bp.post("/auth/password-reset/confirm")
@limiter.limit("10 per 15 minutes")
def password_reset_confirm():
    payload = PasswordResetConfirmSchema().load(request.get_json(silent=True) or {})
    confirm_password_reset(payload["token"], payload["new_password"])
    return jsonify({"message": "Password updated successfully. Please sign in with your new password."})


@auth_bp.patch("/profile")
@require_auth
def update_profile():
    payload = ProfileUpdateSchema().load(request.get_json(silent=True) or {})
    user = update_own_profile(g.current_user, payload)
    return jsonify({"user": serialize_user(user, include_flats=True)})


@auth_bp.post("/profile/change-password")
@require_auth
def change_password():
    payload = ChangePasswordSchema().load(request.get_json(silent=True) or {})
    change_own_password(
        g.current_user,
        payload["current_password"],
        payload["new_password"],
        g.user_session.id if g.user_session else None,
    )
    return jsonify({"message": "Password changed successfully. Other active sessions were signed out."})
