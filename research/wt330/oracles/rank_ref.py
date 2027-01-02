"""Offline-Referenz: Spearman-Rangkorrelation ohne Abhängigkeiten."""
from math import sqrt


def _ranks(values):
    """Ränge ab 1; Bindungen erhalten den mittleren Rang."""
    order = sorted(range(len(values)), key=lambda i: values[i])
    ranks = [0.0] * len(values)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and values[order[j + 1]] == values[order[i]]:
            j += 1
        mean = (i + j) / 2 + 1
        for k in range(i, j + 1):
            ranks[order[k]] = mean
        i = j + 1
    return ranks


def rho(xs, ys):
    """Spearman-Korrelation (Pearson auf mittleren Rängen).

    None bei weniger als zwei Paaren oder konstanter Reihe.
    """
    n = min(len(xs), len(ys))
    if len(xs) != len(ys) or n < 2:
        return None
    rx, ry = _ranks(list(xs)), _ranks(list(ys))
    mx, my = sum(rx) / n, sum(ry) / n
    sxx = sum((a - mx) ** 2 for a in rx)
    syy = sum((b - my) ** 2 for b in ry)
    if sxx == 0 or syy == 0:
        return None
    sxy = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    return sxy / sqrt(sxx * syy)

