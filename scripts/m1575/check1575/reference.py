"""Unabhängige Referenz: ATR-Trailing-Stop auf 120 Stundenbars (M15.72).

Bars sind (open, high, low, close) oder Dicts mit diesen Schlüsseln.
"""

N_BARS = 120
FIRST = 14
ATR_LEN = 14
ARM = 0.10
MULT = 2.0
EPS = 1e-12  # Gleitkomma: 100*1.10 darf 110 nicht verfehlen


def _ohlc(bar):
    if isinstance(bar, dict):
        return bar["open"], bar["high"], bar["low"], bar["close"]
    o, h, l, c = bar
    return o, h, l, c


def _true_ranges(bars):
    rows = [_ohlc(b) for b in bars]
    out = []
    prev_close = rows[0][0]  # vor Bar 0: Open von Bar 0 als Vorclose
    for _, hi, lo, cl in rows:
        out.append(max(hi - lo, abs(hi - prev_close), abs(lo - prev_close)))
        prev_close = cl
    return out


def trail(bars, side):
    """Gibt den Exit-Index (h+1) oder 120 zurück, wenn die Linie nie greift."""
    if len(bars) != N_BARS:
        raise ValueError("genau 120 Bars erwartet")
    if side not in (1, -1):
        raise ValueError("side muss +1 oder -1 sein")
    opens = [_ohlc(b)[0] for b in bars]
    tr = _true_ranges(bars)
    entry = opens[0]
    best = entry
    line = None
    for h in range(FIRST, 119):
        best = max(opens[: h + 1]) if side == 1 else min(opens[: h + 1])
        armed = best >= entry * (1 + ARM) * (1 - EPS) if side == 1 else best <= entry * (1 - ARM) * (1 + EPS)
        if armed:
            atr = sum(tr[h - ATR_LEN : h]) / ATR_LEN
            new = best - side * MULT * atr
            if line is None:
                line = new
            else:
                line = max(line, new) if side == 1 else min(line, new)
        if line is not None:
            if (side == 1 and opens[h] <= line) or (side == -1 and opens[h] >= line):
                return h + 1
    return N_BARS
