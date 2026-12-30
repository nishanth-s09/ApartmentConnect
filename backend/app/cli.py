"""Flask CLI commands: create-management, seed-demo, run-job."""
from __future__ import annotations

import getpass
import os

import click
from flask import Flask

from app.core.audit import log_audit
from app.core.security import hash_password, utcnow, validate_password_strength
from app.extensions import db
from app.modules.auth.models import User
from app.seeds.demo_seed import seed_green_meadows
from app.services.scheduler import (
    cleanup_expired_sessions_and_tokens,
    expire_outdated_notices,
    run_complaint_escalation,
)


def register_cli_commands(app: Flask) -> None:
    @app.cli.command("create-management")
    @click.option("--email", default=None, help="Management email (or MANAGEMENT_EMAIL env var).")
    @click.option("--name", default=None, help="Full name (or MANAGEMENT_NAME env var).")
    @click.option("--phone", default=None, help="Optional phone number.")
    def create_management(email: str | None, name: str | None, phone: str | None):
        """Bootstrap the first Management account safely (no plaintext password args)."""
        email = (email or os.environ.get("MANAGEMENT_EMAIL") or click.prompt("Management email")).strip().lower()
        name = (name or os.environ.get("MANAGEMENT_NAME") or click.prompt("Full name")).strip()
        password = os.environ.get("MANAGEMENT_PASSWORD") or getpass.getpass("Password (min 10 chars, mixed): ")

        if db.session.query(User.id).filter_by(email=email).first() is not None:
            raise click.ClickException(f"User with email {email} already exists.")
        err = validate_password_strength(password)
        if err:
            raise click.ClickException(err)

        user = User(
            email=email,
            full_name=name,
            phone=phone,
            role="management",
            status="active",
            password_hash=hash_password(password),
            approved_at=utcnow(),
            is_demo=False,
        )
        db.session.add(user)
        db.session.flush()
        log_audit("management_bootstrapped", "user", user.id, actor=None, after_state={"email": email})
        db.session.commit()
        click.echo(f"Created Management account for {email}.")

    @app.cli.command("seed-demo")
    def seed_demo():
        """Seed fictional Green Meadows Residency demo data (reads passwords from .env)."""
        try:
            summary = seed_green_meadows()
        except RuntimeError as exc:
            raise click.ClickException(str(exc))
        click.echo(
            "Seed complete (Demo data): "
            f"{summary['total_blocks']} blocks, {summary['total_flats']} flats, {summary['total_users']} users "
            f"(+{summary['blocks_created']} blocks, +{summary['flats_created']} flats created)."
        )

    @app.cli.command("run-job")
    @click.argument(
        "job_name",
        type=click.Choice(["session_cleanup", "notice_expiry", "complaint_escalation"]),
    )
    def run_job(job_name: str):
        """Run a scheduled background job manually."""
        if job_name == "session_cleanup":
            result = cleanup_expired_sessions_and_tokens(app)
        elif job_name == "notice_expiry":
            result = expire_outdated_notices(app)
        else:
            result = run_complaint_escalation(app)
        click.echo(f"{job_name} result: {result}")
