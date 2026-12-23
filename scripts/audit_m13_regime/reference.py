"""Unabhängige Referenz für Intraday-Trigger (M13.17/M13.19, nur offline für #2352).

Bars: [open, high, low, close, quoteVolume, takerBuyQuote].
"""

OPEN, HIGH, LOW, CLOSE, QV, TBQ = range(6)


def _squeeze_signal(bars, i):
    if i < 29:
        return False
    if bars[i][CLOSE] < 1.03 * bars[i - 14][OPEN]:
        return False
    if not (bars[i][CLOSE] / bars[i - 4][OPEN] > bars[i - 5][CLOSE] / bars[i - 9][OPEN]):
        return False
    recent = sum(b[QV] for b in bars[i - 14:i + 1])
    prior = sum(b[QV] for b in bars[i - 29:i - 14])
    if recent <= 0 or prior <= 0 or recent < 2 * prior:
        return False
    qv = bars[i][QV]
    if qv <= 0:
        return False
    return bars[i][TBQ] / qv >= 0.6


def _first_exec(bars, signal):
    n = len(bars)
    for i in range(n):
        if signal(i):
            idx = i + 2  # Ausführung am Open von Bar i+2
            return idx if idx < n else None
    return None


def triggers(bars, dist):
    """Liefert (squeeze_exit, partial_exit): erster Ausführungsindex oder None."""
    bars = list(bars or [])
    try:
        squeeze = _first_exec(bars, lambda i: _squeeze_signal(bars, i))
    except (ZeroDivisionError, TypeError, IndexError):
        squeeze = None
    if bars:
        level = bars[0][OPEN] * (1 - dist)
        partial = _first_exec(bars, lambda i: bars[i][CLOSE] <= level)
    else:
        partial = None
    return squeeze, partial
