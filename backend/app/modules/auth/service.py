"""Authentication, session lifecycle, and password reset service logic."""
from __future__ import annotations

from datetime import timedelta

from flask import current_app, request

from app.core.audit import log_audit, record_login_attempt
from app.core.security import (
    dummy_verify_password,
    generate_token,
    hash_password,
    hash_token,
    utcnow,
    verify_password,
)
from app.errors import AppError
from app.extensions import db
from app.modules.auth.models import PasswordResetToken, User, UserSession
from app.services.email import send_email
from app.services.notifications import notify_role, notify_user

ROLE_REDIRECTS = {
    "management": "/management",
    "resident": "/resident",
    "security": "/security",
}


def serialize_user(user: User, include_flats: bool = False) -> dict:
    data = {
        "id": str(user.id),
        "email": user.email,
        "full_name": user.full_name,
        "phone": user.phone,
        "role": user.role,
        "status": user.status,
        "rejection_reason": user.rejection_reason,
        "registration_note": user.registration_note,
        "approved_at": user.approved_at.isoformat() if user.approved_at else None,
        "last_login_at": user.last_login_at.isoformat() if user.last_login_at else None,
        "is_demo": user.is_demo,
        "created_at": user.created_at.isoformat() if user.created_at else None,
    }
    if include_flats:
        from app.modules.property.models import Block, Flat, FlatResidency

        rows = (
            db.session.query(FlatResidency, Flat, Block)
            .join(Flat, Flat.id == FlatResidency.flat_id)
            .join(Block, Block.id == Flat.block_id)
            .filter(FlatResidency.user_id == user.id, FlatResidency.is_active.is_(True))
            .order_by(Block.code, Flat.flat_number)
            .all()
        )
        data["active_flats"] = [
            {
                "residency_id": str(res.id),
                "flat_id": str(flat.id),
                "flat_number": flat.flat_number,
                "block_code": block.code,
                "block_name": block.name,
                "floor_number": flat.floor_number,
                "residency_type": res.residency_type,
                "is_billing_contact": res.is_billing_contact
                or flat.billing_contact_user_id == user.id,
                "move_in_date": res.move_in_date.isoformat(),
            }
            for res, flat, block in rows
        ]
    return data


def revoke_all_user_sessions(user_id, except_session_id=None) -> int:
    now = utcnow()
    query = db.session.query(UserSession).filter(
        UserSession.user_id == user_id, UserSession.revoked_at.is_(None)
    )
    if except_session_id is not None:
        query = query.filter(UserSession.id != except_session_id)
    count = query.update({"revoked_at": now}, synchronize_session=False)
    return count


def register_resident(payload: dict) -> User:
    email = payload["email"].strip().lower()
    if db.session.query(User.id).filter_by(email=email).first() is not None:
        raise AppError(
            "An account with this email already exists.",
            "EMAIL_EXISTS",
            409,
        )

    user = User(
        email=email,
        password_hash=hash_password(payload["password"]),
        full_name=payload["full_name"].strip(),
        phone=(payload.get("phone") or "").strip() or None,
        role="resident",  # Strictly forced; never trusts client role input
        status="pending",
        registration_note=(payload.get("registration_note") or "").strip() or None,
        is_demo=False,
    )
    db.session.add(user)
    db.session.flush()

    notify_role(
        "management",
        "resident_pending",
        "New resident registration pending approval",
        f"{user.full_name} ({user.email}) registered and is awaiting approval.",
        "/management/residents",
    )
    log_audit(
        action="resident_registered",
        entity_type="user",
        entity_id=user.id,
        actor=None,
        after_state={"email": user.email, "role": "resident", "status": "pending"},
    )
    db.session.commit()
    return user


def authenticate_and_create_session(email_raw: str, password_raw: str) -> tuple[User, str, str, int]:
    email = email_raw.strip().lower()
    user = db.session.query(User).filter_by(email=email).first()

    if user is None:
        dummy_verify_password(password_raw)
        record_login_attempt(email, success=False, failure_reason="unknown_email")
        db.session.commit()
        raise AppError("Invalid email or password.", "INVALID_CREDENTIALS", 401)

    if not verify_password(password_raw, user.password_hash):
        record_login_attempt(email, success=False, user=user, failure_reason="wrong_password")
        db.session.commit()
        raise AppError("Invalid email or password.", "INVALID_CREDENTIALS", 401)

    if user.status == "pending":
        record_login_attempt(email, success=False, user=user, failure_reason="pending_approval")
        db.session.commit()
        raise AppError(
            "Your registration is awaiting Management approval. You will be notified once approved.",
            "ACCOUNT_PENDING",
            403,
        )
    if user.status == "rejected":
        record_login_attempt(email, success=False, user=user, failure_reason="rejected")
        db.session.commit()
        raise AppError(
            "Your registration was rejected. Please contact apartment management.",
            "ACCOUNT_REJECTED",
            403,
        )
    if user.status != "active":
        record_login_attempt(email, success=False, user=user, failure_reason=f"status_{user.status}")
        db.session.commit()
        raise AppError(
            "This account is inactive. Please contact apartment management.",
            "ACCOUNT_INACTIVE",
            403,
        )

    now = utcnow()
    if user.role == "security":
        max_delta = timedelta(hours=current_app.config["SECURITY_SESSION_MAX_HOURS"])
    else:
        max_delta = timedelta(days=current_app.config["SESSION_MAX_DAYS"])

    raw_session_token = generate_token(32)
    raw_csrf_token = generate_token(24)

    session_row = UserSession(
        user_id=user.id,
        token_hash=hash_token(raw_session_token),
        csrf_token_hash=hash_token(raw_csrf_token),
        ip_address=(request.headers.get("X-Forwarded-For", "").split(",")[0].strip() or request.remote_addr or "")[:64],
        user_agent=(request.headers.get("User-Agent") or "")[:500],
        expires_at=now + max_delta,
        last_seen_at=now,
    )
    db.session.add(session_row)

    is_suspicious, suspicious_reason = record_login_attempt(email, success=True, user=user)
    user.last_login_at = now

    if is_suspicious and suspicious_reason:
        notify_user(
            user.id,
            "suspicious_login",
            "Suspicious login detected",
            suspicious_reason,
            ROLE_REDIRECTS.get(user.role, "/"),
        )
        if user.role != "management":
            notify_role(
                "management",
                "suspicious_login",
                f"Suspicious login: {user.full_name}",
                suspicious_reason,
                "/management/audit-logs",
            )
        send_email(
            user.email,
            "ApartmentConnect Security Alert: Suspicious Login",
            f"A suspicious sign-in was detected on your account.\nReason: {suspicious_reason}\nIf this was not you, change your password immediately.",
        )

    db.session.commit()
    return user, raw_session_token, raw_csrf_token, int(max_delta.total_seconds())


def request_password_reset(email_raw: str) -> None:
    """Always returns cleanly without revealing whether the email exists."""
    email = email_raw.strip().lower()
    user = db.session.query(User).filter_by(email=email, status="active").first()
    if user is None:
        return

    now = utcnow()
    # Invalidate any prior unused reset tokens
    db.session.query(PasswordResetToken).filter(
        PasswordResetToken.user_id == user.id,
        PasswordResetToken.used_at.is_(None),
    ).update({"used_at": now}, synchronize_session=False)

    raw_token = generate_token(32)
    ttl = current_app.config["PASSWORD_RESET_TTL_MINUTES"]
    reset_row = PasswordResetToken(
        user_id=user.id,
        token_hash=hash_token(raw_token),
        expires_at=now + timedelta(minutes=ttl),
    )
    db.session.add(reset_row)
    log_audit(
        action="password_reset_requested",
        entity_type="user",
        entity_id=user.id,
        actor=user,
    )
    db.session.commit()

    reset_link = f"{current_app.config['APP_BASE_URL']}/reset-password?token={raw_token}"
    send_email(
        user.email,
        "ApartmentConnect Password Reset",
        f"Hello {user.full_name},\n\nUse this single-use link to reset your password (expires in {ttl} minutes):\n{reset_link}\n\nIf you did not request this, you can safely ignore this message.",
    )


def confirm_password_reset(raw_token: str, new_password: str) -> None:
    now = utcnow()
    token_hash = hash_token(raw_token.strip())
    reset_row = db.session.query(PasswordResetToken).filter_by(token_hash=token_hash).first()

    if reset_row is None or reset_row.used_at is not None:
        raise AppError("This password reset link is invalid or already used.", "INVALID_TOKEN", 400)

    expires_at = reset_row.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=now.tzinfo)
    if expires_at <= now:
        raise AppError("This password reset link has expired.", "TOKEN_EXPIRED", 400)

    user = db.session.get(User, reset_row.user_id)
    if user is None or user.status != "active":
        raise AppError("Account is not eligible for password reset.", "INVALID_ACCOUNT", 400)

    user.password_hash = hash_password(new_password)
    reset_row.used_at = now
    revoke_all_user_sessions(user.id)
    log_audit(
        action="password_reset_completed",
        entity_type="user",
        entity_id=user.id,
        actor=user,
    )
    db.session.commit()


def update_own_profile(user: User, payload: dict) -> User:
    before = {"full_name": user.full_name, "phone": user.phone}
    if "full_name" in payload:
        user.full_name = payload["full_name"].strip()
    if "phone" in payload:
        user.phone = (payload.get("phone") or "").strip() or None
    after = {"full_name": user.full_name, "phone": user.phone}
    log_audit(
        action="profile_updated",
        entity_type="user",
        entity_id=user.id,
        actor=user,
        before_state=before,
        after_state=after,
    )
    db.session.commit()
    return user


def change_own_password(user: User, current_password: str, new_password: str, current_session_id) -> None:
    if not verify_password(current_password, user.password_hash):
        raise AppError("Current password is incorrect.", "INVALID_CREDENTIALS", 400)
    user.password_hash = hash_password(new_password)
    revoke_all_user_sessions(user.id, except_session_id=current_session_id)
    log_audit(
        action="password_changed",
        entity_type="user",
        entity_id=user.id,
        actor=user,
    )
    db.session.commit()
