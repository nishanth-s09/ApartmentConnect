"""Pure-Python ReportLab PDF receipt generator (Windows & Render friendly)."""
from __future__ import annotations

import io

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

from app.core.money import format_inr_from_paise


def build_payment_receipt_pdf(
    apartment_name: str,
    receipt_number: str,
    flat_number: str,
    payer_name: str,
    billing_period: str,
    base_amount_paise: int,
    late_fee_paise: int,
    total_amount_paise: int,
    payment_ref: str,
    verified_at_str: str,
    is_demo: bool = False,
) -> bytes:
    """Return valid PDF bytes representing an official immutable payment receipt."""
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    width, height = A4

    deep_teal = colors.HexColor("#183B38")
    muted = colors.HexColor("#526066")
    border = colors.HexColor("#E8EAE5")

    # Header band
    c.setFillColor(deep_teal)
    c.rect(0, height - 34 * mm, width, 34 * mm, stroke=0, fill=1)
    c.setFillColor(colors.HexColor("#F7F7F2"))
    c.setFont("Helvetica-Bold", 18)
    c.drawString(20 * mm, height - 18 * mm, apartment_name)
    c.setFont("Helvetica", 10)
    subtitle = "Maintenance Payment Receipt" + (" (DEMO DATA)" if is_demo else "")
    c.drawString(20 * mm, height - 25 * mm, subtitle)

    # Receipt metadata
    y = height - 50 * mm
    c.setFillColor(deep_teal)
    c.setFont("Helvetica-Bold", 12)
    c.drawString(20 * mm, y, f"Receipt No: {receipt_number}")
    c.setFont("Helvetica", 10)
    c.setFillColor(muted)
    c.drawRightString(width - 20 * mm, y, f"Verified: {verified_at_str}")

    y -= 14 * mm
    c.setStrokeColor(border)
    c.line(20 * mm, y, width - 20 * mm, y)
    y -= 10 * mm

    rows = [
        ("Flat Number", flat_number),
        ("Paid By", payer_name),
        ("Billing Period", billing_period),
        ("Payment Reference", payment_ref),
        ("Payment Mode", "Razorpay Test Mode"),
    ]
    for label, val in rows:
        c.setFillColor(muted)
        c.setFont("Helvetica", 10)
        c.drawString(22 * mm, y, label)
        c.setFillColor(deep_teal)
        c.setFont("Helvetica-Bold", 10)
        c.drawString(75 * mm, y, str(val))
        y -= 8 * mm

    # Line items table
    y -= 6 * mm
    c.setFillColor(colors.HexColor("#E8EAE5"))
    c.rect(20 * mm, y - 2 * mm, width - 40 * mm, 9 * mm, stroke=0, fill=1)
    c.setFillColor(deep_teal)
    c.setFont("Helvetica-Bold", 10)
    c.drawString(24 * mm, y + 1 * mm, "Description")
    c.drawRightString(width - 24 * mm, y + 1 * mm, "Amount (INR)")
    y -= 10 * mm

    c.setFont("Helvetica", 10)
    c.drawString(24 * mm, y, f"Monthly Maintenance ({billing_period})")
    c.drawRightString(width - 24 * mm, y, format_inr_from_paise(base_amount_paise).replace("₹", "INR "))
    y -= 8 * mm

    if late_fee_paise > 0:
        c.drawString(24 * mm, y, "One-time Late Fee")
        c.drawRightString(width - 24 * mm, y, format_inr_from_paise(late_fee_paise).replace("₹", "INR "))
        y -= 8 * mm

    c.setStrokeColor(deep_teal)
    c.line(20 * mm, y, width - 20 * mm, y)
    y -= 8 * mm
    c.setFont("Helvetica-Bold", 12)
    c.drawString(24 * mm, y, "Total Paid")
    c.drawRightString(width - 24 * mm, y, format_inr_from_paise(total_amount_paise).replace("₹", "INR "))

    # Footer
    c.setFillColor(muted)
    c.setFont("Helvetica", 8)
    c.drawString(
        20 * mm,
        18 * mm,
        "This is a computer-generated immutable receipt from ApartmentConnect. Ledger corrections use adjustment entries.",
    )

    c.showPage()
    c.save()
    return buf.getvalue()
