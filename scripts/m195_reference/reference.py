"""Unabhängige Referenz (M19.48, Refs #2625): Minutenpfad und Ordermodelle.

Nur Standardbibliothek, reine Offline-Forschung, kein Datenzugriff.

Annahmen (Auslegung des Auftrags):
- "Minute n" ist 1-basiert, also Minute 5 = b[4]; "erste 5 Minuten" = b[0:5].
- 'peak'/'trough' sind 1-basierte Minuten (1..240), erstes Vorkommen.
- 'fills' nutzt dagegen den 0-basierten Index (b[0] -> 0), Fenster 0..4.
- Oberes Viertel: close >= lo + 0.75 * (hi - lo), Schwelle inklusive.
"""

WINDOW = 240
EARLY = 5
LIMIT_FACTORS = (0.995, 0.99)


def independent(b, prev):
    if len(b) < WINDOW + 1:
        raise ValueError("mindestens 241 Minutenkerzen nötig")
    open0 = b[0]["open"]
    if not open0 > 0:
        raise ValueError("open0 muss positiv sein")
    win = b[:WINDOW]
    highs = [c["high"] for c in win]
    lows = [c["low"] for c in win]
    hi_max, lo_min = max(highs), min(lows)

    early = b[:EARLY]
    close5 = early[-1]["close"]
    e_hi = max(c["high"] for c in early)
    e_lo = min(c["low"] for c in early)
    span = e_hi - e_lo
    up = close5 > open0

    fills = []
    for f in LIMIT_FACTORS:
        limit = open0 * f
        idx = None
        for i, c in enumerate(early):
            if c["low"] < limit and c["volume"] > 0:
                idx = i
                break
        fills.append(idx)

    return {
        "mfe": hi_max / open0 - 1,
        "mae": lo_min / open0 - 1,
        "peak": highs.index(hi_max) + 1,
        "trough": lows.index(lo_min) + 1,
        "up": up,
        "recover": up and e_lo < open0,
        "upper": span > 0 and close5 >= e_lo + 0.75 * span,
        "volume": sum(c["volume"] for c in early) > prev["volume"] / 3,
        "fail": close5 < prev["low"],
        "fills": fills,
    }
