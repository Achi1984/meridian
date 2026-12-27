"""RE93/RE94 Monatsquoten (Referenz, nur stdlib, synthetisch testbar)."""

WINDOWS = (50, 100, 200)
STEP = 0.25


def _quota_re93(closes, i):
    below = 0
    for w in WINDOWS:
        window = closes[i - w + 1:i + 1]
        if closes[i] < sum(window) / w:
            below += 1
    return 1.0 - STEP * below


def paths(closes, months, breadth):
    """Gibt (re93, re94) zurueck: je eine Quote pro Signalabend."""
    if len(breadth) != len(months):
        raise ValueError("breadth und months muessen gleich lang sein")
    re93, re94 = [], []
    prev = 1.0
    for i, b in zip(months, breadth):
        if i < 199 or i >= len(closes):
            raise ValueError("Signalindex ausserhalb des gueltigen Bereichs")
        q = _quota_re93(closes, i)
        re93.append(q)
        t = q
        if b is not None and b < 0.5:
            t = max(t - STEP, STEP)
        level = min(t, prev + STEP)
        re94.append(level)
        prev = level
    return re93, re94
