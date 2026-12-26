"""Email provider abstraction: local console capture in dev, SMTP-ready for prod."""
from __future__ import annotations

import smtplib
from email.message import EmailMessage
from typing import Protocol

from flask import Flask, current_app


class EmailProvider(Protocol):
    def send(self, to_email: str, subject: str, body_text: str) -> None: ...


class ConsoleEmailProvider:
    """Development email capture — prints structured output to local console only."""

    def __init__(self, logger) -> None:
        self.logger = logger

    def send(self, to_email: str, subject: str, body_text: str) -> None:
        self.logger.info(
            "\n--- [DEV CONSOLE EMAIL CAPTURE] ---\nTo: %s\nSubject: %s\n%s\n-----------------------------------",
            to_email,
            subject,
            body_text,
        )


class SMTPEmailProvider:
    """Production SMTP email provider configured purely via environment variables."""

    def __init__(
        self,
        host: str,
        port: int,
        username: str,
        password: str,
        sender: str,
    ) -> None:
        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self.sender = sender

    def send(self, to_email: str, subject: str, body_text: str) -> None:
        if not self.host:
            raise RuntimeError("SMTP_HOST is not configured.")
        msg = EmailMessage()
        msg["From"] = self.sender
        msg["To"] = to_email
        msg["Subject"] = subject
        msg.set_content(body_text)
        with smtplib.SMTP(self.host, self.port, timeout=15) as server:
            server.starttls()
            if self.username:
                server.login(self.username, self.password)
            server.send_message(msg)


def get_email_provider(app: Flask | None = None) -> EmailProvider:
    target = app or current_app
    provider_name = target.config.get("EMAIL_PROVIDER", "console")
    if provider_name == "smtp":
        return SMTPEmailProvider(
            host=target.config.get("SMTP_HOST", ""),
            port=target.config.get("SMTP_PORT", 587),
            username=target.config.get("SMTP_USERNAME", ""),
            password=target.config.get("SMTP_PASSWORD", ""),
            sender=target.config.get("EMAIL_FROM", "noreply@example.com"),
        )
    return ConsoleEmailProvider(target.logger)


def send_email(to_email: str, subject: str, body_text: str) -> None:
    try:
        get_email_provider().send(to_email, subject, body_text)
    except Exception as exc:
        # Never leak mail server errors or break auth flow silently
        current_app.logger.warning("Email delivery failed for %s: %s", to_email, exc)
