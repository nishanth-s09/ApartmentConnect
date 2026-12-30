"""Billing generation, late-fee sweep, and immutable payment/ledger settlement."""
from __future__ import annotations

import uuid
from datetime import date, timedelta

from app.core.security import utcnow
from app.extensions import db
from app.modules.payments.models import LedgerEntry, MaintenanceInvoice, Payment, PaymentOrder
from app.modules.property.models import Flat, FlatResidency
from app.modules.property.service import get_or_create_settings
from app.services.notifications import notify_user


def _billing_period_due_date(billing_period: str, due_day: int) -> date:
    year_str, month_str = billing_period.split("-")
    year, month = int(year_str), int(month_str)
    safe_day = max(1, min(due_day, 28))
    return date(year, month, safe_day)


def generate_monthly_dues(billing_period: str | None = None, is_demo: bool = False) -> dict[str, int]:
    """Idempotently generate maintenance invoices for every active occupied flat."""
    settings = get_or_create_settings()
    period = billing_period or date.today().strftime("%Y-%m")
    due_date = _billing_period_due_date(period, settings.due_day_of_month)

    active_flat_ids = [
        fid
        for (fid,) in db.session.query(FlatResidency.flat_id)
        .filter(FlatResidency.is_active.is_(True))
        .distinct()
        .all()
    ]
    created = 0
    skipped = 0
    for fid in active_flat_ids:
        existing = (
            db.session.query(MaintenanceInvoice.id)
            .filter_by(flat_id=fid, billing_period=period)
            .first()
        )
        if existing is not None:
            skipped += 1
            continue
        flat = db.session.get(Flat, fid)
        base = int(settings.default_maintenance_paise)
        inv = MaintenanceInvoice(
            flat_id=fid,
            billed_user_id=flat.billing_contact_user_id if flat else None,
            billing_period=period,
            base_amount_paise=base,
            late_fee_paise=0,
            total_amount_paise=base,
            due_date=due_date,
            status="unpaid",
            late_fee_applied=False,
            is_demo=is_demo,
        )
        db.session.add(inv)
        created += 1
        if inv.billed_user_id:
            notify_user(
                inv.billed_user_id,
                "invoice_generated",
                f"Maintenance bill ready ({period})",
                f"Flat {flat.flat_number if flat else ''} · Due {due_date.isoformat()}.",
                "/resident/payments",
            )
    if created:
        db.session.commit()
    return {"created": created, "skipped": skipped, "period": period}


def apply_overdue_late_fees(as_of_date: date | None = None) -> int:
    """Apply configured one-time late fee to unpaid overdue invoices past grace days."""
    settings = get_or_create_settings()
    today = as_of_date or date.today()
    cutoff = today - timedelta(days=int(settings.late_fee_grace_days))
    fee = int(settings.late_fee_paise)
    if fee <= 0:
        return 0

    overdue = (
        db.session.query(MaintenanceInvoice)
        .filter(
            MaintenanceInvoice.status == "unpaid",
            MaintenanceInvoice.late_fee_applied.is_(False),
            MaintenanceInvoice.due_date < cutoff,
        )
        .all()
    )
    for inv in overdue:
        inv.late_fee_paise = fee
        inv.total_amount_paise = int(inv.base_amount_paise) + fee
        inv.late_fee_applied = True
    if overdue:
        db.session.commit()
    return len(overdue)


def settle_verified_payment(
    invoice: MaintenanceInvoice,
    payer_user_id,
    amount_paise: int,
    razorpay_order_id: str | None,
    razorpay_payment_id: str,
) -> Payment:
    """Atomically insert immutable Payment + LedgerEntry and mark invoice paid."""
    existing = (
        db.session.query(Payment)
        .filter_by(razorpay_payment_id=razorpay_payment_id)
        .first()
    )
    if existing is not None:
        return existing

    now = utcnow()
    receipt_no = f"REC-{invoice.billing_period.replace('-', '')}-{uuid.uuid4().hex[:6].upper()}"
    payment = Payment(
        invoice_id=invoice.id,
        flat_id=invoice.flat_id,
        payer_user_id=payer_user_id,
        amount_paise=int(amount_paise),
        currency="INR",
        provider="razorpay_test",
        razorpay_order_id=razorpay_order_id,
        razorpay_payment_id=razorpay_payment_id,
        status="verified",
        receipt_number=receipt_no,
        verified_at=now,
    )
    db.session.add(payment)
    db.session.flush()

    flat = db.session.get(Flat, invoice.flat_id)
    db.session.add(
        LedgerEntry(
            entry_type="credit",
            category="maintenance",
            amount_paise=int(amount_paise),
            direction="inflow",
            description=f"Maintenance payment for flat {flat.flat_number if flat else ''} ({invoice.billing_period})",
            reference_payment_id=payment.id,
            recorded_by=payer_user_id,
            entry_date=now.date(),
            is_demo=invoice.is_demo,
        )
    )

    invoice.status = "paid"
    invoice.paid_at = now

    if razorpay_order_id:
        order = db.session.query(PaymentOrder).filter_by(provider_order_id=razorpay_order_id).first()
        if order is not None:
            order.status = "paid"

    notify_user(
        payer_user_id,
        "payment_verified",
        f"Payment verified — {receipt_no}",
        f"Maintenance bill {invoice.billing_period} settled. Receipt is ready to download.",
        "/resident/payments",
    )
    db.session.commit()
    return payment
