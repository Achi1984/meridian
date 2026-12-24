"""Unabhängige Referenz für das Squeeze-Signal (Refs #2366). Nur Standardbibliothek.

bars: Liste abgeschlossener Minutenbars, je Bar eine Liste
[Open, High, Low, Close, Quotevolumen, Taker].
"""

MIN_BARS = 60
RATIO = 1.05
VOLUME_FACTOR = 2.0
WINDOW = 15

OPEN, CLOSE, QUOTE = 0, 3, 4


def first_trigger(bars):
    """Kleinste Anzahl n >= 60 abgeschlossener Minuten, bei der gilt:
    close(n-1) / open(n-60) >= 1.05 und Quotevolumen der letzten 15 Minuten
    >= 2x Quotevolumen der 15 Minuten davor (vorheriges > 0). Sonst None."""
    for n in range(MIN_BARS, len(bars) + 1):
        open_ref = bars[n - MIN_BARS][OPEN]
        if open_ref <= 0:
            continue
        if bars[n - 1][CLOSE] / open_ref < RATIO:
            continue
        last = sum(b[QUOTE] for b in bars[n - WINDOW:n])
        prev = sum(b[QUOTE] for b in bars[n - 2 * WINDOW:n - WINDOW])
        if prev > 0 and last >= VOLUME_FACTOR * prev:
            return n
    return None
