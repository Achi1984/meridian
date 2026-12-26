"""Prüfreferenz M19.26: Ausstieg mit Volumen und Trend (nur Standardbibliothek, synthetisch)."""
from statistics import median

MIN_INDEX = 100
HORIZON = 16
VOL_WINDOW = 96
GAIN = 1.02
DRAWDOWN = 0.99
TREND_LAG = 4


def exit_at(b, i):
    """Ausstiegsindex (Verkauf zum open) für Einstieg zum open von Bar i, sonst None."""
    if i < MIN_INDEX or i + HORIZON >= len(b):
        return None
    entry = b[i]["open"]
    high = None
    for k in range(i, i + HORIZON):
        c = b[k]["close"]
        high = c if high is None else max(high, c)
        if high < GAIN * entry or c > DRAWDOWN * high:
            continue
        med = median(x["volume"] for x in b[k - VOL_WINDOW:k])
        if b[k]["volume"] < med or c < b[k - TREND_LAG]["close"]:
            return k + 1
    return i + HORIZON
