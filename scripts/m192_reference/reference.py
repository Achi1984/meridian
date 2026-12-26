"""Unabhängige Referenz für dynamische Ausstiege (M19.18). Nur Offline-Forschung."""

HOLD = 16
ARM = 1.02
GIVEBACK = 0.99


def exits(b, signals, trail):
    """Liefert (i, j): Long-Einstieg am Open von i, Ausstieg am Open von j."""
    n = len(b)
    out = []
    free_from = 0
    for i in signals:
        if i < free_from or i < 0 or i + HOLD >= n:
            continue
        j = i + HOLD
        if trail:
            entry = b[i]["open"]
            high = None
            armed = False
            for k in range(i, i + HOLD):
                c = b[k]["close"]
                high = c if high is None or c > high else high
                if not armed and c >= ARM * entry:
                    armed = True
                if armed and c <= GIVEBACK * high:
                    j = k + 1
                    break
        out.append((i, j))
        free_from = j
    return out
