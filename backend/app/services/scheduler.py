"""APScheduler background job setup with PostgreSQL advisory lock guard.

Phase 1A approved default #3: run inside a single worker process with threads;
toggle RUN_SCHEDULER=false when scaling out to Render Cron / dedicated worker.
"""
from __future__ import annotations

from apscheduler.schedulers.background import BackgroundScheduler
from flask import Flask
from sqlalchemy import text

from app.core.security import utcnow
from app.extensions import db

LOCK_ID_SESSION_CLEANUP = 8801001


def cleanup_expired_sessions_and_tokens(app: Flask) -> dict[str, int]:
    """Purge expired/revoked sessions and expired/used password reset tokens."""
    with app.app_context():
        acquired = db.session.execute(
            text("SELECT pg_try_advisory_lock(:lock_id)"),
            {"lock_id": LOCK_ID_SESSION_CLEANUP},
        ).scalar()
        if not acquired:
            return {"skipped": 1, "sessions_deleted": 0, "tokens_deleted": 0}

        try:
            from app.modules.auth.models import PasswordResetToken, UserSession

            now = utcnow()
            sessions_deleted = (
                db.session.query(UserSession)
                .filter(
                    (UserSession.expires_at <= now)
                    | (UserSession.revoked_at.is_not(None))
                )
                .delete(synchronize_session=False)
            )
            tokens_deleted = (
                db.session.query(PasswordResetToken)
                .filter(
                    (PasswordResetToken.expires_at <= now)
                    | (PasswordResetToken.used_at.is_not(None))
                )
                .delete(synchronize_session=False)
            )
            db.session.commit()
            return {
                "skipped": 0,
                "sessions_deleted": sessions_deleted,
                "tokens_deleted": tokens_deleted,
            }
        finally:
            db.session.execute(
                text("SELECT pg_advisory_unlock(:lock_id)"),
                {"lock_id": LOCK_ID_SESSION_CLEANUP},
            )
            db.session.commit()


def init_scheduler(app: Flask) -> BackgroundScheduler | None:
    if not app.config.get("RUN_SCHEDULER") or app.config.get("TESTING"):
        return None
    if app.extensions.get("apscheduler") is not None:
        return app.extensions["apscheduler"]

    scheduler = BackgroundScheduler(timezone=app.config.get("APP_TIMEZONE", "Asia/Kolkata"))
    scheduler.add_job(
        func=cleanup_expired_sessions_and_tokens,
        args=[app],
        trigger="cron",
        hour=3,
        minute=15,
        id="session_cleanup",
        replace_existing=True,
        coalesce=True,
        max_instances=1,
    )
    scheduler.start()
    app.extensions["apscheduler"] = scheduler
    return scheduler
