"""Session resolution, deny-by-default role decorators, and ownership helpers."""
from __future__ import annotations

from datetime import timedelta
from functools import wraps
from typing import Any, Callable

from flask import current_app, g, request

from app.core.security import hash_token, utcnow
from app.errors import AppError
from app.extensions import db

VALID_ROLES = {"management", "resident", "security"}


def load_current_session() -> None:
    """Resolve active session cookie into flask.g (called before every request)."""
    g.current_user = None
    g.user_session = None
    g.session_csrf_raw = None

    raw_token = request.cookies.get(current_app.config["SESSION_COOKIE_NAME"])
    if not raw_token:
        return

    from app.modules.auth.models import User, UserSession

    token_hash = hash_token(raw_token)
    session_row = db.session.query(UserSession).filter_by(token_hash=token_hash).first()
    if session_row is None or session_row.revoked_at is not None:
        return

    now = utcnow()
    expires_at = session_row.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=now.tzinfo)
    if expires_at <= now:
        session_row.revoked_at = now
        db.session.commit()
        return

    # Enforce idle timeout (default 12h)
    idle_limit = timedelta(hours=current_app.config["SESSION_IDLE_HOURS"])
    last_seen = session_row.last_seen_at or session_row.created_at
    if last_seen.tzinfo is None:
        last_seen = last_seen.replace(tzinfo=now.tzinfo)
    if now - last_seen > idle_limit:
        session_row.revoked_at = now
        db.session.commit()
        return

    user = db.session.get(User, session_row.user_id)
    if user is None or user.status != "active":
        session_row.revoked_at = now
        db.session.commit()
        return

    # Update sliding activity sparingly (at most every 60s)
    if (now - last_seen).total_seconds() >= 60:
        session_row.last_seen_at = now
        db.session.commit()

    g.current_user = user
    g.user_session = session_row


def require_auth(fn: Callable[..., Any]):
    """Require the user to be authenticated."""

    @wraps(fn)
    def wrapper(*args: Any, **kwargs: Any):
        if getattr(g, "current_user", None) is None:
            raise AppError("Authentication required.", "UNAUTHORIZED", 401)
        return fn(*args, **kwargs)

    return wrapper


def require_role(*roles: str):
    """Allow access only to users with the specified roles."""
    allowed = set(roles)

    def decorator(fn: Callable[..., Any]):
        @wraps(fn)
        @require_auth
        def wrapper(*args: Any, **kwargs: Any):
            user = g.current_user
            role = getattr(user, "role", None)
            if hasattr(role, "value"):
                role = role.value
            if role not in allowed:
                raise AppError(
                    "You do not have permission to access this resource.",
                    "FORBIDDEN",
                    403,
                )
            return fn(*args, **kwargs)

        return wrapper

    return decorator


# Aliases kept compatible with the notices module and newer blueprints
require_roles = require_role


def require_management(fn: Callable[..., Any]):
    """Allow Management users only."""
    return require_role("management")(fn)


def require_security(fn: Callable[..., Any]):
    """Allow Security users only."""
    return require_role("security")(fn)


def require_resident(fn: Callable[..., Any]):
    """Allow Resident users only."""
    return require_role("resident")(fn)


def user_has_active_flat(user_id, flat_id) -> bool:
    from app.modules.property.models import FlatResidency

    row = (
        db.session.query(FlatResidency.id)
        .filter_by(user_id=user_id, flat_id=flat_id, is_active=True)
        .first()
    )
    return row is not None
