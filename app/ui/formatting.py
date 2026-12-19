"""Ekranda sayı ve tarih gösterimi (Türkçe biçim)."""
from datetime import date
from typing import Optional


def format_quantity(amount: float, unit: str = "") -> str:
    if float(amount).is_integer():
        text = "{:,.0f}".format(amount)
    else:
        text = "{:,.2f}".format(amount).rstrip("0").rstrip(".")
    text = text.replace(",", "\0").replace(".", ",").replace("\0", ".")
    return "{} {}".format(text, unit).strip()


def format_date(value: Optional[date]) -> str:
    return value.strftime("%d.%m.%Y") if value else ""
