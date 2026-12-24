"""Unabhängige Referenz für Holm-Korrektur und Planung (nur Standardbibliothek)."""
import math
from statistics import NormalDist

GAMMA = 0.5772156649015329  # Euler-Mascheroni
_N = NormalDist()


def phi_inv(p):
    return _N.inv_cdf(p)


def holm(p):
    """Holm-korrigierte p-Werte (einseitig), in Eingabereihenfolge."""
    m = len(p)
    for v in p:
        if not 0.0 <= v <= 1.0:
            raise ValueError("p-Wert außerhalb [0, 1]")
    order = sorted(range(m), key=lambda i: p[i])
    out = [0.0] * m
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (m - rank) * p[i]))
        out[i] = running
    return out


def threshold(n):
    if n < 1:
        raise ValueError("n muss >= 1 sein")
    if n == 1:
        return 3.0
    v = (1 - GAMMA) * phi_inv(1 - 1 / n) + GAMMA * phi_inv(1 - 1 / (n * math.e))
    return max(3.0, v)


def weeks(n, effect):
    if not effect > 0:
        raise ValueError("effect muss positiv sein")
    z = max(threshold(n), phi_inv(1 - 0.05 / n))
    return math.ceil(((z + phi_inv(0.8)) / effect) ** 2)
