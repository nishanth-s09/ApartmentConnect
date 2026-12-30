"""APScheduler background job setup with PostgreSQL advisory lock guards.

Registered jobs:
  - session_cleanup (daily 03:15 IST)
  - notice_expiry (hourly)
  - complaint_escalation (every 15 minutes)
"""
from __future__ import annotations

from apscheduler.schedulers.background import BackgroundScheduler
from flask import Flask
from sqlalchemy import text

from app.core.security import utcnow
from app.extensions import db

LOCK_ID_SESSION_CLEANUP = 8801001
LOCK_ID_NOTICE_EXPIRY = 8801002
LOCK_ID_COMPLAINT_ESCALATION = 8801003
LOCK_ID_MONTHLY_DUES = 8801004
LOCK_ID_LATE_FEES = 8801005


def _with_advisory_lock(app: Flask, lock_id: int, fn):
    with app.app_context():
        acquired = db.session.execute(
            text("SELECT pg_try_advisory_lock(:lock_id)"),
            {"lock_id": lock_id},
        ).scalar()
        if not acquired:
            return {"skipped": 1}
        try:
            return fn()
        finally:
            db.session.execute(
                text("SELECT pg_advisory_unlock(:lock_id)"),
                {"lock_id": lock_id},
            )
            db.session.commit()


def cleanup_expired_sessions_and_tokens(app: Flask) -> dict[str, int]:
    def _run():
        from app.modules.auth.models import PasswordResetToken, UserSession

        now = utcnow()
        sessions_deleted = (
            db.session.query(UserSession)
            .filter((UserSession.expires_at <= now) | (UserSession.revoked_at.is_not(None)))
            .delete(synchronize_session=False)
        )
        tokens_deleted = (
            db.session.query(PasswordResetToken)
            .filter((PasswordResetToken.expires_at <= now) | (PasswordResetToken.used_at.is_not(None)))
            .delete(synchronize_session=False)
        )
        db.session.commit()
        return {"skipped": 0, "sessions_deleted": sessions_deleted, "tokens_deleted": tokens_deleted}

    return _with_advisory_lock(app, LOCK_ID_SESSION_CLEANUP, _run)


def expire_outdated_notices(app: Flask) -> dict[str, int]:
    def _run():
        from app.modules.notices.models import Notice

        now = utcnow()
        expired_count = (
            db.session.query(Notice)
            .filter(Notice.is_active.is_(True), Notice.expires_at.is_not(None), Notice.expires_at <= now)
            .update({"is_active": False}, synchronize_session=False)
        )
        db.session.commit()
        return {"skipped": 0, "notices_expired": expired_count}

    return _with_advisory_lock(app, LOCK_ID_NOTICE_EXPIRY, _run)


def run_complaint_escalation(app: Flask) -> dict[str, int]:
    def _run():
        from app.modules.complaints.service import escalate_overdue_complaints

        count = escalate_overdue_complaints()
        return {"skipped": 0, "complaints_escalated": count}

    return _with_advisory_lock(app, LOCK_ID_COMPLAINT_ESCALATION, _run)


def run_monthly_dues_generation(app: Flask) -> dict[str, int | str]:
    def _run():
        from app.modules.payments.service import generate_monthly_dues

        return {"skipped": 0, **generate_monthly_dues()}

    return _with_advisory_lock(app, LOCK_ID_MONTHLY_DUES, _run)


def run_late_fee_application(app: Flask) -> dict[str, int]:
    def _run():
        from app.modules.payments.service import apply_overdue_late_fees

        return {"skipped": 0, "late_fees_applied": apply_overdue_late_fees()}

    return _with_advisory_lock(app, LOCK_ID_LATE_FEES, _run)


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
    scheduler.add_job(
        func=expire_outdated_notices,
        args=[app],
        trigger="interval",
        hours=1,
        id="notice_expiry",
        replace_existing=True,
        coalesce=True,
        max_instances=1,
    )
    scheduler.add_job(
        func=run_complaint_escalation,
        args=[app],
        trigger="interval",
        minutes=15,
        id="complaint_escalation",
        replace_existing=True,
        coalesce=True,
        max_instances=1,
    )
    scheduler.start()
    app.extensions["apscheduler"] = scheduler
    return scheduler
