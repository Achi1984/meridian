"""Kontrollrechnung für Zwangskäufe: Nominalwert einer Ausführung."""
import math


def _positive_finite(value):
    if isinstance(value, bool) or value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(number) or number <= 0:
        return None
    return number


def notional(side, filled_quantity, average_price):
    """Produkt aus Menge und Preis bei BUY, sonst 0.0.

    Mengen und Preise dürfen Zahlen oder Dezimalstrings sein. Ungültige,
    nicht endliche oder nicht positive Werte ergeben 0.0.
    """
    if not isinstance(side, str) or side.strip().upper() != "BUY":
        return 0.0
    quantity = _positive_finite(filled_quantity)
    price = _positive_finite(average_price)
    if quantity is None or price is None:
        return 0.0
    result = quantity * price
    return result if math.isfinite(result) else 0.0
