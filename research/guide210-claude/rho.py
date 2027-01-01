"""Guide210: seitenbereinigte Pearson-Korrelation zweier 4h-Renditereihen."""
from math import sqrt

MIN_N = 180


def rho(a, b, sa, sb):
    """Pearson(a, b) * sa * sb; None bei < 180 Werten, konstanter Reihe oder Längenfehler."""
    n = len(a)
    if n != len(b) or n < MIN_N:
        return None
    ma, mb = sum(a) / n, sum(b) / n
    va = sum((x - ma) ** 2 for x in a)
    vb = sum((y - mb) ** 2 for y in b)
    if va == 0 or vb == 0:
        return None
    cov = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    return cov / sqrt(va * vb) * sa * sb
