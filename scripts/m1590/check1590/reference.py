"""Unabhängige Referenz: Ausstieg, Runner-Signal und AUC (nur Standardbibliothek)."""
import math
from statistics import median


def _num(x):
    return (not isinstance(x, bool) and isinstance(x, (int, float))
            and math.isfinite(x))


def _field(bar, name, idx):
    if isinstance(bar, dict):
        return bar[name]
    return bar[idx]


def extend_short(entry, bars, last_open):
    """bars: 120 Stundenkerzen (Open, High, Low, Close) ab Stunde 120.

    Erste Kerze h (120..239) mit High >= entry: (h, max(Open, entry), 'breakeven').
    Sonst (240, last_open, 'expiry').
    """
    for i, bar in enumerate(bars):
        o = _field(bar, "open", 0)
        h = _field(bar, "high", 1)
        if h >= entry:
            return (120 + i, max(o, entry), "breakeven")
    return (240, last_open, "expiry")


def runner_signal(opens, volumes):
    """True, wenn Open D > alle 20 vorherigen Opens und Umsatz D-1 >= 3 * Median der 20 davor."""
    try:
        opens = list(opens)
        volumes = list(volumes)
    except TypeError:
        return False
    if len(opens) != 21 or len(volumes) != 21:
        return False
    if not all(_num(v) and v > 0 for v in opens + volumes):
        return False
    if not opens[-1] > max(opens[:-1]):
        return False
    return volumes[-1] >= 3 * median(volumes[:-1])


def auc(scores, labels):
    """ROC-AUC über Rangsummen (mittlere Ränge bei Gleichstand); None, wenn eine Klasse fehlt."""
    scores = list(scores)
    labels = list(labels)
    if len(scores) != len(labels):
        raise ValueError("scores und labels müssen gleich lang sein")
    n = len(scores)
    pos = sum(1 for l in labels if l)
    neg = n - pos
    if pos == 0 or neg == 0:
        return None
    order = sorted(range(n), key=lambda i: scores[i])
    ranks = [0.0] * n
    i = 0
    while i < n:
        j = i
        while j + 1 < n and scores[order[j + 1]] == scores[order[i]]:
            j += 1
        avg = (i + j) / 2 + 1
        for k in range(i, j + 1):
            ranks[order[k]] = avg
        i = j + 1
    rank_pos = sum(ranks[k] for k in range(n) if labels[k])
    return (rank_pos - pos * (pos + 1) / 2) / (pos * neg)
