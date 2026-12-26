"""Audit log and login history recording helpers."""
from __future__ import annotations

from datetime import timedelta
from typing import Any

from flask import request

from app.core.security import utcnow
from app.extensions import db


def _client_ip() -> str:
    return (request.headers.get("X-Forwarded-For", "").split(",")[0].strip() or request.remote_addr or "")[:64]


def _user_agent() -> str:
    return (request.headers.get("User-Agent") or "")[:500]


def log_audit(
    action: str,
    entity_type: str,
    entity_id=None,
    actor=None,
    before_state: dict[str, Any] | None = None,
    after_state: dict[str, Any] | None = None,
    reason: str | None = None,
) -> None:
    from app.modules.audit.models import AuditLog

    entry = AuditLog(
        actor_id=actor.id if actor is not None else None,
        actor_role=actor.role if actor is not None else "system",
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        before_state=before_state,
        after_state=after_state,
        reason=reason,
        ip_address=_client_ip(),
    )
    db.session.add(entry)


def record_login_attempt(
    email_attempted: str,
    success: bool,
    user=None,
    failure_reason: str | None = None,
) -> tuple[bool, str | None]:
    """Save login history and evaluate suspicious-login heuristics."""
    from app.modules.audit.models import LoginHistory

    ip_address = _client_ip()
    user_agent = _user_agent()
    is_suspicious = False
    suspicious_reason = None

    if success and user is not None:
        cutoff = utcnow() - timedelta(minutes=15)
        recent_failures = (
            db.session.query(LoginHistory.id)
            .filter(
                LoginHistory.email_attempted == email_attempted.lower(),
                LoginHistory.success.is_(False),
                LoginHistory.created_at >= cutoff,
            )
            .count()
        )
        if recent_failures >= 3:
            is_suspicious = True
            suspicious_reason = f"{recent_failures} failed login attempts followed by success within 15 minutes."
        elif user.role == "management":
            known_ip = (
                db.session.query(LoginHistory.id)
                .filter(
                    LoginHistory.user_id == user.id,
                    LoginHistory.success.is_(True),
                    LoginHistory.ip_address == ip_address,
                )
                .first()
            )
            prior_any = (
                db.session.query(LoginHistory.id)
                .filter(LoginHistory.user_id == user.id, LoginHistory.success.is_(True))
                .first()
            )
            if prior_any is not None and known_ip is None:
                is_suspicious = True
                suspicious_reason = f"Management login from new IP address ({ip_address})."

    entry = LoginHistory(
        user_id=user.id if user is not None else None,
        email_attempted=email_attempted.lower(),
        success=success,
        failure_reason=failure_reason,
        ip_address=ip_address,
        user_agent=user_agent,
        is_suspicious=is_suspicious,
        suspicious_reason=suspicious_reason,
    )
    db.session.add(entry)
    return is_suspicious, suspicious_reason
