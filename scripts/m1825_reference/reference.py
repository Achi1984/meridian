"""M18.25 unabhängige Referenz (nur Standardbibliothek).

bars: Folge (open, high, low, close) normalisierter Minuten, Einstiegskurs = 1.
Erster Eintrag = Einstiegsminute, letzter Eintrag = End-Open-Minute.
"""

EPS = 1e-13
NO_HALF = 7201


def short(bars, stop):
    n = len(bars)
    if n == 0:
        raise ValueError("bars leer")
    last = n - 1
    o = [b[0] for b in bars]
    h = [b[1] for b in bars]
    lo = [b[2] for b in bars]
    c = [b[3] for b in bars]

    def scan(start, thr_at):
        for i in range(start, last):  # Berührung nur vor End-Open
            thr = thr_at(i)
            if h[i] >= thr - EPS:
                return i + 1, max(thr, o[i], o[i + 1])
        return last, o[last]

    t0, _ = scan(0, lambda i: 1 + stop)
    j = NO_HALF
    for k in range(t0):  # Close vor Ende
        if -(c[k] - 1) >= stop:
            if k + 2 < t0:
                j = k + 2
            break
    if j == NO_HALF:
        t, fill = t0, scan(0, lambda i: 1 + stop)[1]
        return t, j, fill

    def thr_at(i):
        if i < j:
            return 1 + stop
        return min(1.0, min([o[j]] + lo[j:i]) + stop)

    t, fill = scan(0, thr_at)
    return t, j, fill


def netto(amt, ratio, fund, fee):
    """Short USDT: amt Nominal, ratio = Exit/Entry (teilgewichtet),
    fund = verdienter Anteil vom Nominal, fee = Satz je Seite."""
    return amt * (1 - ratio) + amt * fund - fee * amt - fee * amt * ratio
