"""Referenzfunktion für den maximalen relativen Drawdown (QT719, #3864)."""
from math import isfinite


def maxdd(values):
    """Maximaler relativer Rückgang einer Kontostandsreihe als positiver Bruchteil.

    `values` enthält positive Kontostände inklusive Start. Beispiel:
    [100, 90] -> 0.1. Ohne Rückgang (oder bei weniger als zwei Werten) 0.0.
    """
    peak = None
    worst = 0.0
    for v in values:
        if isinstance(v, bool) or not isfinite(v) or v <= 0:
            raise ValueError("Kontostände müssen endlich und positiv sein")
        if peak is None or v > peak:
            peak = v
        else:
            worst = max(worst, (peak - v) / peak)
    return worst
