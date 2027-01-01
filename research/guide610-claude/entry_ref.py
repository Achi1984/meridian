"""Guide610 · WLD-Eintritt, unabhängige Referenz (#3777)."""
from decimal import Decimal

WINDOW = 48


def _d(x):
    if isinstance(x, bool):
        raise TypeError("bool nicht erlaubt")
    return x if isinstance(x, Decimal) else Decimal(str(x))


def signal(highs, lows, close, prior, current):
    """+1 bei Ausbruch über alle Hochs, -1 unter alle Tiefs, sonst 0.

    Nur wenn die BTC-Veränderung prior→current in [-2 %, +2 %] liegt.
    Dezimal exakt gerechnet, Grenzen inklusive, Ausbruch strikt.
    """
    highs = [_d(h) for h in highs]
    lows = [_d(v) for v in lows]
    if len(highs) != WINDOW or len(lows) != WINDOW:
        raise ValueError("48 Hochs und 48 Tiefs erwartet")
    c, p, q = _d(close), _d(prior), _d(current)
    if p <= 0 or q <= 0:
        raise ValueError("BTC-Kurse müssen positiv sein")
    # |q/p - 1| <= 0.02  <=>  100*|q-p| <= 2*p
    if 100 * abs(q - p) > 2 * p:
        return 0
    up, down = c > max(highs), c < min(lows)
    if up and not down:
        return 1
    if down and not up:
        return -1
    return 0
