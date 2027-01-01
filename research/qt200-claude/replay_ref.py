"""Unabhängige Gegenrechnung zu scripts/reversal120/paper.py (nur Standardbibliothek, ohne Import daraus)."""


def _median(values):
    v = sorted(values)
    n = len(v)
    return v[n // 2] if n % 2 else (v[n // 2 - 1] + v[n // 2]) / 2


def _signal(bars, i):
    b = bars[i - 1]
    vols = [bars[k]['volume'] for k in range(i - 97, i - 1)]
    return (b['high'] >= 1.02 * bars[i - 4]['open']
            and b['close'] < b['open']
            and b['close'] <= 0.995 * b['high']
            and b['volume'] >= 1.5 * _median(vols))


def entries(bars, first, last):
    """Indizes first..last (einschließlich) mit Signal; nach Treffer frühestens i+8."""
    if first < 97:
        raise ValueError('insufficient lookback')
    out = []
    free = first
    for i in range(first, last + 1):
        if i >= free and _signal(bars, i):
            out.append(i)
            free = i + 8
    return out


def result(trades, bp):
    """Endkapital bei Start 1000, voller Wiederanlage, Long, Gebühr bp je Seite auf Umsatz.

    trades: (entry, exit, funding je ALGO); Funding positiv = Kosten.
    """
    fee = bp / 10000
    cap = 1000.0
    for entry, exit_, funding in trades:
        if not cap > 0:
            break
        qty = cap / entry
        cap += -cap * fee + qty * (exit_ - entry) - qty * exit_ * fee - qty * funding
    return float(cap)
