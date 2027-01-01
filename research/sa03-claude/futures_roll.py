"""Unabhängige Referenz: Futures-Roll mit negativen Preisen (SA03–05).

PnL je Kontrakt = (Schluss - Einstieg) * Menge * Multiplikator * Richtung.
Die Lücke zwischen altem Verkaufs- und neuem Kaufpreis erzeugt keinen Gewinn.
Gebühr: bp je Seite auf das absolute Nominal |Preis| * Menge * Multiplikator.
"""
from decimal import Decimal as D


class RollPriceMissing(ValueError):
    """Fehlender Rollpreis sperrt die Berechnung."""


def _price(x, name):
    if x is None:
        raise RollPriceMissing(f"Rollpreis fehlt: {name}")
    return D(str(x))


def roll_pnl(side, qty, mult, entry, path, roll_out, roll_in, close, fee_bp=12):
    """side: 'long' | 'short'. path: Preise des alten Kontrakts bis zum Roll."""
    if side not in ("long", "short"):
        raise ValueError("side")
    sign = D(1) if side == "long" else D(-1)
    entry = _price(entry, "entry")
    roll_out = _price(roll_out, "roll_out")
    roll_in = _price(roll_in, "roll_in")
    close = _price(close, "close")
    for i, p in enumerate(path):
        _price(p, f"path[{i}]")
    q, m = D(qty), D(mult)
    gross_old = (roll_out - entry) * q * m * sign  # Pfad netto; Zwischenkurse ändern Summe nicht
    gross_new = (close - roll_in) * q * m * sign
    fee_rate = D(fee_bp) / D(10000)
    fees = sum(abs(p) * q * m * fee_rate for p in (entry, roll_out, roll_in, close))
    gross = gross_old + gross_new
    return {"gross": gross, "fees": fees, "net": gross - fees}
