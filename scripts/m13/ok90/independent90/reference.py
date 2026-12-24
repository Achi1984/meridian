"""Unabhängige Kontrolle: maximaler Rückgang (Drawdown) einer Kontowertfolge."""

import math


def drawdown(equity):
    """Maximaler prozentualer Rückgang vom bisherigen Maximum, in Prozent, positiv.

    equity: nichtleere Folge positiver, endlicher Kontowerte.
    Beispiel: [100, 90] -> 10.0
    """
    values = list(equity)
    if not values:
        raise ValueError("equity darf nicht leer sein")
    peak = None
    worst = 0.0
    for v in values:
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            raise ValueError(f"ungültiger Kontowert: {v!r}")
        if not math.isfinite(v) or v <= 0:
            raise ValueError(f"ungültiger Kontowert: {v!r}")
        if peak is None or v > peak:
            peak = v
        worst = max(worst, (peak - v) / peak * 100.0)
    return worst
