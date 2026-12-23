"""Unabhängige Referenz für Intraday-Trigger (M13.17/M13.19, offline für #2352).

bars: Liste von [open, high, low, close, quoteVolume, takerBuyQuote].
Nach abgeschlossenem Bar i erfolgt die Ausführung zum Open von Bar i+2.
"""

LOOKBACK = 30
TAKER_MIN = 0.60


def _exec(i, n):
    j = i + 2
    return j if j < n else None


def _squeeze_at(bars, i):
    o = lambda k: bars[k][0]
    c = lambda k: bars[k][3]
    if not c(i) >= 1.03 * o(i - 14):
        return False
    if o(i - 4) <= 0 or o(i - 9) <= 0:
        return False
    if not c(i) / o(i - 4) > c(i - 5) / o(i - 9):
        return False
    cur = sum(bars[k][4] for k in range(i - 14, i + 1))
    prev = sum(bars[k][4] for k in range(i - 29, i - 14))
    if not (cur > 0 and prev > 0 and cur >= 2 * prev):
        return False
    # Taker-Anteil: Summe takerBuyQuote / Summe quoteVolume über i-14..i
    taker = sum(bars[k][5] for k in range(i - 14, i + 1))
    return taker / cur >= TAKER_MIN


def triggers(bars, dist):
    """Liefert (squeeze_exit, partial_exit): erster Ausführungsindex oder None."""
    n = len(bars)
    squeeze = None
    for i in range(LOOKBACK - 1, n):
        if _exec(i, n) is None:
            break
        if _squeeze_at(bars, i):
            squeeze = i + 2
            break
    partial = None
    if n:
        level = bars[0][0] * (1 - dist)
        for i in range(n):
            if _exec(i, n) is None:
                break
            if bars[i][3] <= level:
                partial = i + 2
                break
    return squeeze, partial
