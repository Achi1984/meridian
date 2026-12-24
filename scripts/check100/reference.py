"""Unabhängige Referenzklassifikation eines Minutenopen-Pfads."""
from decimal import Decimal
from math import isfinite

DOWN = Decimal("0.9")
UP = Decimal("1.1")


def _dec(x):
    if isinstance(x, bool) or not isinstance(x, (int, float, Decimal)):
        raise TypeError("Preis muss Zahl sein")
    if not isfinite(x) or x <= 0:
        raise ValueError("Preis muss positiv und endlich sein")
    return Decimal(str(x))


def classify(prices):
    """Gibt 'down', 'up', 'reversal' oder 'flat' zurück.

    prices: Minutenopens inklusive Einstieg (erstes) und Ende (letztes).
    down: zuerst mindestens 10 % unter Einstieg.
    up: zuerst mindestens 10 % darüber und Ende weiterhin mindestens 10 % darüber.
    reversal: zuerst mindestens 10 % darüber, Ende darunter.
    """
    values = [_dec(p) for p in prices]
    if not values:
        raise ValueError("leerer Pfad")
    entry = values[0]
    down_level = entry * DOWN
    up_level = entry * UP
    for p in values[1:]:
        if p <= down_level:
            return "down"
        if p >= up_level:
            return "up" if values[-1] >= up_level else "reversal"
    return "flat"
