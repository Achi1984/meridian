"""Gegenrechnung der Teilmengen (M13.81, Refs #2393). Nur Standardbibliothek."""
from decimal import Decimal

MIN_USDT = Decimal("5")


def _dec(value, name, positive=True):
    if isinstance(value, bool):
        raise ValueError(f"{name} ungültig")
    d = Decimal(str(value))
    if not d.is_finite() or (positive and d <= 0):
        raise ValueError(f"{name} muss positiv und endlich sein")
    return d


def split(lots, step, price):
    """Ganze Lotanzahl für den Teilrückkauf: floor(lots/2).

    0, falls Teilwert oder Restwert unter 5 USDT liegt.
    """
    if isinstance(lots, bool) or not isinstance(lots, int) or lots <= 0:
        raise ValueError("lots muss eine positive ganze Zahl sein")
    step_d = _dec(step, "step")
    price_d = _dec(price, "price")
    part = lots // 2
    rest = lots - part
    unit = step_d * price_d
    if part * unit < MIN_USDT or rest * unit < MIN_USDT:
        return 0
    return part
