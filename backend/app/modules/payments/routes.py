"""Invoices, Razorpay Test Mode checkout, HMAC webhooks, and PDF receipt routes."""
from __future__ import annotations

import json
import os
import re

from flask import Blueprint, Response, current_app, g, jsonify, request
from marshmallow import Schema, fields, validate

from app.core.audit import log_audit
from app.core.authz import require_management, require_role, user_has_active_flat
from app.core.security import utcnow
from app.core.validators import parse_uuid
from app.errors import AppError
from app.extensions import db
from app.modules.auth.models import User
from app.modules.payments.models import MaintenanceInvoice, Payment, PaymentOrder, WebhookEvent
from app.modules.payments.provider import (
    create_razorpay_test_order,
    is_razorpay_configured,
    verify_payment_signature,
    verify_webhook_signature,
)
from app.modules.payments.service import generate_monthly_dues, settle_verified_payment
from app.modules.property.models import Flat, FlatResidency
from app.modules.property.service import get_or_create_settings
from app.services.pdf_receipts import build_payment_receipt_pdf

payments_bp = Blueprint("payments", __name__, url_prefix="/api/v1")

PERIOD_RE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


class GenerateDuesSchema(Schema):
    billing_period = fields.String(required=True, validate=validate.Regexp(PERIOD_RE))


class WaiveInvoiceSchema(Schema):
    reason = fields.String(required=True, validate=validate.Length(min=5, max=500))


class CreateOrderSchema(Schema):
    invoice_id = fields.UUID(required=True)


class VerifyPaymentSchema(Schema):
    invoice_id = fields.UUID(required=True)
    razorpay_order_id = fields.String(required=True)
    razorpay_payment_id = fields.String(required=True)
    razorpay_signature = fields.String(required=True)


def _active_flat_ids(user_id):
    return [
        fid
        for (fid,) in db.session.query(FlatResidency.flat_id)
        .filter_by(user_id=user_id, is_active=True)
        .all()
    ]


def _serialize_invoice(inv: MaintenanceInvoice) -> dict:
    flat = db.session.get(Flat, inv.flat_id)
    billed = db.session.get(User, inv.billed_user_id) if inv.billed_user_id else None
    payment = db.session.query(Payment).filter_by(invoice_id=inv.id, status="verified").first()
    return {
        "id": str(inv.id),
        "flat_id": str(inv.flat_id),
        "flat_number": flat.flat_number if flat else "",
        "billed_user_name": billed.full_name if billed else "—",
        "billing_period": inv.billing_period,
        "base_amount_paise": int(inv.base_amount_paise),
        "late_fee_paise": int(inv.late_fee_paise),
        "total_amount_paise": int(inv.total_amount_paise),
        "due_date": inv.due_date.isoformat(),
        "status": inv.status,
        "late_fee_applied": inv.late_fee_applied,
        "waive_reason": inv.waive_reason,
        "paid_at": inv.paid_at.isoformat() if inv.paid_at else None,
        "payment_id": str(payment.id) if payment else None,
        "receipt_number": payment.receipt_number if payment else None,
        "is_demo": inv.is_demo,
    }


def _serialize_payment(p: Payment) -> dict:
    flat = db.session.get(Flat, p.flat_id)
    payer = db.session.get(User, p.payer_user_id)
    inv = db.session.get(MaintenanceInvoice, p.invoice_id)
    return {
        "id": str(p.id),
        "invoice_id": str(p.invoice_id),
        "billing_period": inv.billing_period if inv else "",
        "flat_number": flat.flat_number if flat else "",
        "payer_name": payer.full_name if payer else "Resident",
        "amount_paise": int(p.amount_paise),
        "currency": p.currency,
        "provider": p.provider,
        "razorpay_payment_id": p.razorpay_payment_id,
        "status": p.status,
        "receipt_number": p.receipt_number,
        "verified_at": p.verified_at.isoformat() if p.verified_at else None,
    }


@payments_bp.get("/payments/config-status")
@require_role("management", "resident")
def payment_config_status():
    return jsonify(
        {
            "mode": current_app.config.get("RAZORPAY_MODE", "unconfigured"),
            "configured": is_razorpay_configured(),
        }
    )


@payments_bp.get("/invoices")
@require_role("management", "resident")
def list_invoices():
    query = db.session.query(MaintenanceInvoice)
    if g.current_user.role == "resident":
        flat_ids = _active_flat_ids(g.current_user.id)
        if not flat_ids:
            return jsonify({"items": []})
        query = query.filter(MaintenanceInvoice.flat_id.in_(flat_ids))
    status = request.args.get("status", "").strip().lower()
    if status:
        query = query.filter(MaintenanceInvoice.status == status)
    period = request.args.get("period", "").strip()
    if period:
        query = query.filter(MaintenanceInvoice.billing_period == period)

    items = query.order_by(MaintenanceInvoice.billing_period.desc(), MaintenanceInvoice.created_at.desc()).all()
    return jsonify({"items": [_serialize_invoice(i) for i in items]})


@payments_bp.post("/invoices/generate")
@require_management
def trigger_generate_dues():
    payload = GenerateDuesSchema().load(request.get_json(silent=True) or {})
    result = generate_monthly_dues(payload["billing_period"])
    log_audit(
        "invoices_generated",
        "maintenance_invoice",
        actor=g.current_user,
        after_state=result,
    )
    db.session.commit()
    return jsonify(result), 201


@payments_bp.post("/invoices/<raw_id>/waive")
@require_management
def waive_invoice(raw_id: str):
    inv_id = parse_uuid(raw_id)
    payload = WaiveInvoiceSchema().load(request.get_json(silent=True) or {})
    inv = db.session.get(MaintenanceInvoice, inv_id)
    if inv is None:
        raise AppError("Invoice not found.", "NOT_FOUND", 404)
    if inv.status != "unpaid":
        raise AppError("Only unpaid invoices can be waived.", "INVALID_STATE", 409)
    inv.status = "waived"
    inv.waive_reason = payload["reason"].strip()
    log_audit(
        "invoice_waived",
        "maintenance_invoice",
        inv.id,
        actor=g.current_user,
        reason=inv.waive_reason,
    )
    db.session.commit()
    return jsonify({"invoice": _serialize_invoice(inv)})


@payments_bp.post("/payments/create-order")
@require_role("resident")
def create_order():
    payload = CreateOrderSchema().load(request.get_json(silent=True) or {})
    inv = db.session.get(MaintenanceInvoice, payload["invoice_id"])
    if inv is None:
        raise AppError("Invoice not found.", "NOT_FOUND", 404)
    if not user_has_active_flat(g.current_user.id, inv.flat_id):
        raise AppError("You cannot pay invoices for another flat.", "FORBIDDEN", 403)
    if inv.status != "unpaid":
        raise AppError("This invoice is already settled or waived.", "INVALID_STATE", 409)

    order_info = create_razorpay_test_order(
        int(inv.total_amount_paise),
        f"inv-{inv.billing_period}-{str(inv.id)[:8]}",
    )
    order_row = PaymentOrder(
        invoice_id=inv.id,
        flat_id=inv.flat_id,
        payer_user_id=g.current_user.id,
        provider="razorpay_test",
        provider_order_id=str(order_info["order_id"]),
        amount_paise=int(inv.total_amount_paise),
        currency="INR",
        status="created",
    )
    db.session.add(order_row)
    db.session.commit()
    return jsonify({"order": order_info}), 201


@payments_bp.post("/payments/verify")
@require_role("resident")
def verify_checkout_payment():
    payload = VerifyPaymentSchema().load(request.get_json(silent=True) or {})
    inv = db.session.get(MaintenanceInvoice, payload["invoice_id"])
    if inv is None or not user_has_active_flat(g.current_user.id, inv.flat_id):
        raise AppError("Invoice not found.", "NOT_FOUND", 404)

    secret = os.environ.get("RAZORPAY_KEY_SECRET", "").strip()
    if not verify_payment_signature(
        payload["razorpay_order_id"],
        payload["razorpay_payment_id"],
        payload["razorpay_signature"],
        secret,
    ):
        raise AppError("Invalid payment signature.", "INVALID_SIGNATURE", 400)

    payment = settle_verified_payment(
        invoice=inv,
        payer_user_id=g.current_user.id,
        amount_paise=int(inv.total_amount_paise),
        razorpay_order_id=payload["razorpay_order_id"],
        razorpay_payment_id=payload["razorpay_payment_id"],
    )
    return jsonify({"payment": _serialize_payment(payment)}), 200


@payments_bp.post("/webhooks/razorpay")
def razorpay_webhook():
    """Server-to-server webhook: raw-body HMAC-SHA256 verification + idempotent event log."""
    raw_body = request.get_data(cache=True, as_text=False)
    sig_header = request.headers.get("X-Razorpay-Signature", "")
    webhook_secret = os.environ.get("RAZORPAY_WEBHOOK_SECRET", "").strip()

    if not webhook_secret:
        raise AppError("Webhook secret is not configured.", "WEBHOOK_NOT_CONFIGURED", 503)

    if not verify_webhook_signature(raw_body, sig_header, webhook_secret):
        raise AppError("Invalid webhook signature.", "INVALID_SIGNATURE", 401)

    try:
        data = json.loads(raw_body.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        raise AppError("Invalid webhook JSON body.", "BAD_REQUEST", 400)

    event_id = str(request.headers.get("X-Razorpay-Event-Id") or data.get("event_id") or "").strip()
    if not event_id:
        raise AppError("Missing webhook event ID.", "BAD_REQUEST", 400)

    existing = (
        db.session.query(WebhookEvent)
        .filter_by(provider="razorpay", event_id=event_id)
        .first()
    )
    if existing is not None:
        return jsonify({"status": "duplicate_ignored", "event_id": event_id}), 200

    evt = WebhookEvent(
        provider="razorpay",
        event_id=event_id,
        event_type=str(data.get("event", "unknown")),
        payload=data,
        signature_valid=True,
        processed_at=utcnow(),
    )
    db.session.add(evt)

    if data.get("event") == "payment.captured":
        pay_entity = (data.get("payload") or {}).get("payment", {}).get("entity", {})
        order_id = pay_entity.get("order_id")
        rzp_pay_id = pay_entity.get("id")
        if order_id and rzp_pay_id:
            order = db.session.query(PaymentOrder).filter_by(provider_order_id=order_id).first()
            if order is not None:
                inv = db.session.get(MaintenanceInvoice, order.invoice_id)
                if inv is not None and inv.status == "unpaid":
                    settle_verified_payment(
                        invoice=inv,
                        payer_user_id=order.payer_user_id,
                        amount_paise=int(order.amount_paise),
                        razorpay_order_id=order_id,
                        razorpay_payment_id=rzp_pay_id,
                    )
                    return jsonify({"status": "processed", "event_id": event_id}), 200

    db.session.commit()
    return jsonify({"status": "recorded", "event_id": event_id}), 200


@payments_bp.get("/payments")
@require_role("management", "resident")
def list_payments():
    query = db.session.query(Payment)
    if g.current_user.role == "resident":
        flat_ids = _active_flat_ids(g.current_user.id)
        if not flat_ids:
            return jsonify({"items": []})
        query = query.filter(Payment.flat_id.in_(flat_ids))
    items = query.order_by(Payment.created_at.desc()).all()
    return jsonify({"items": [_serialize_payment(p) for p in items]})


@payments_bp.get("/payments/<raw_id>/receipt")
@require_role("management", "resident")
def download_receipt(raw_id: str):
    payment_id = parse_uuid(raw_id)
    payment = db.session.get(Payment, payment_id)
    if payment is None:
        raise AppError("Payment not found.", "NOT_FOUND", 404)
    if g.current_user.role == "resident" and not user_has_active_flat(g.current_user.id, payment.flat_id):
        raise AppError("You do not have permission to download this receipt.", "FORBIDDEN", 403)

    inv = db.session.get(MaintenanceInvoice, payment.invoice_id)
    flat = db.session.get(Flat, payment.flat_id)
    payer = db.session.get(User, payment.payer_user_id)
    settings = get_or_create_settings()

    pdf_bytes = build_payment_receipt_pdf(
        apartment_name=settings.apartment_name,
        receipt_number=payment.receipt_number or f"REC-{str(payment.id)[:8].upper()}",
        flat_number=flat.flat_number if flat else "",
        payer_name=payer.full_name if payer else "Resident",
        billing_period=inv.billing_period if inv else "",
        base_amount_paise=int(inv.base_amount_paise) if inv else int(payment.amount_paise),
        late_fee_paise=int(inv.late_fee_paise) if inv else 0,
        total_amount_paise=int(payment.amount_paise),
        payment_ref=payment.razorpay_payment_id or str(payment.id),
        verified_at_str=payment.verified_at.isoformat() if payment.verified_at else "",
        is_demo=bool(inv.is_demo) if inv else False,
    )
    resp = Response(pdf_bytes, mimetype="application/pdf")
    resp.headers["Content-Disposition"] = f'attachment; filename="{payment.receipt_number or "receipt"}.pdf"'
    resp.headers["X-Content-Type-Options"] = "nosniff"
    return resp
