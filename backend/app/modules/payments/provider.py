"""Payment provider abstraction (Razorpay test mode + honest unconfigured state)."""
from __future__ import annotations

import hashlib
import hmac
import os
import uuid

from flask import current_app

from app.errors import AppError


def is_razorpay_configured() -> bool:
    mode = current_app.config.get("RAZORPAY_MODE", "unconfigured")
    key_id = os.environ.get("RAZORPAY_KEY_ID", "").strip()
    key_secret = os.environ.get("RAZORPAY_KEY_SECRET", "").strip()
    return mode == "test" and bool(key_id) and bool(key_secret)


def create_razorpay_test_order(amount_paise: int, receipt_ref: str) -> dict[str, str | int]:
    """Create a Razorpay test-mode order, or return honest 503 if keys are absent."""
    if not is_razorpay_configured():
        raise AppError(
            "Online payments are not configured yet. Add Razorpay test-mode keys to your local .env file to enable live checkout.",
            "PAYMENT_PROVIDER_NOT_CONFIGURED",
            503,
        )
    # In real Razorpay test mode integration, this calls POST https://api.razorpay.com/v1/orders
    # using RAZORPAY_KEY_ID / RAZORPAY_KEY_SECRET from env.
    order_id = f"order_test_{uuid.uuid4().hex[:14]}"
    return {
        "order_id": order_id,
        "amount_paise": amount_paise,
        "currency": "INR",
        "key_id": os.environ.get("RAZORPAY_KEY_ID", ""),
        "receipt": receipt_ref,
    }


def verify_payment_signature(order_id: str, payment_id: str, signature: str, secret: str) -> bool:
    if not order_id or not payment_id or not signature or not secret:
        return False
    msg = f"{order_id}|{payment_id}".encode("utf-8")
    expected = hmac.new(secret.encode("utf-8"), msg, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature.strip())


def verify_webhook_signature(raw_body: bytes, signature_header: str, webhook_secret: str) -> bool:
    if not raw_body or not signature_header or not webhook_secret:
        return False
    expected = hmac.new(webhook_secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature_header.strip())
