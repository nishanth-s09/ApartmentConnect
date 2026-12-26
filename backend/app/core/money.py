"""Integer paise currency helpers — never use floats for money."""
from __future__ import annotations


def format_inr_from_paise(paise: int) -> str:
    sign = "-" if paise < 0 else ""
    abs_paise = abs(int(paise))
    rupees, rem = divmod(abs_paise, 100)
    if rem == 0:
        return f"{sign}₹{rupees:,}"
    return f"{sign}₹{rupees:,}.{rem:02d}"
