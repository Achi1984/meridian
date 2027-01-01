"""QT419 Maker-Referenz: Limit-Fill-Regel (isolierte Forschung, nur Standardbibliothek)."""
from decimal import Decimal, ROUND_CEILING, ROUND_FLOOR

OFFSET = Decimal("0.0002")  # 2 Basispunkte
TICK = Decimal("0.10")      # USDT


def _dec(x):
    return x if isinstance(x, Decimal) else Decimal(str(x))


def fill(side, opening, low, high):
    """Gibt das Limit als float zurück, wenn es gefüllt wird, sonst None.

    Long (+1): Limit = opening * (1 - 2bp), auf 0,10 abgerundet; Fill bei low < Limit.
    Short (-1): Limit = opening * (1 + 2bp), auf 0,10 aufgerundet; Fill bei high > Limit.
    """
    o, lo, hi = _dec(opening), _dec(low), _dec(high)
    if side == 1:
        limit = (o * (1 - OFFSET) / TICK).to_integral_value(ROUND_FLOOR) * TICK
        return float(limit) if lo < limit else None
    if side == -1:
        limit = (o * (1 + OFFSET) / TICK).to_integral_value(ROUND_CEILING) * TICK
        return float(limit) if hi > limit else None
    raise ValueError("side muss +1 oder -1 sein")
