"""Unabhängige Referenz: maximaler relativer Drawdown (M20.06, #2925)."""
import math


def drawdown(equity):
    """Maximaler relativer Drawdown (0..1) einer Equityfolge inkl. offener Bewertungen.

    Gültig: nicht leere Folge positiver, endlicher Zahlen (kein bool).
    Sonst ValueError.
    """
    if isinstance(equity, (str, bytes)):
        raise ValueError("equity muss eine Folge von Zahlen sein")
    try:
        values = list(equity)
    except TypeError:
        raise ValueError("equity muss eine Folge von Zahlen sein")
    if not values:
        raise ValueError("equity ist leer")
    peak = None
    worst = 0.0
    for v in values:
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            raise ValueError("ungültiger Wert: %r" % (v,))
        if not math.isfinite(v) or v <= 0:
            raise ValueError("Wert muss positiv und endlich sein: %r" % (v,))
        if peak is None or v > peak:
            peak = v
        dd = (peak - v) / peak
        if dd > worst:
            worst = dd
    return worst
