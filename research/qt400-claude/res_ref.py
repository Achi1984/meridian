"""QT399 · unabhängige Residualrechnung (nur Standardbibliothek)."""
import math


def _num(v):
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        raise ValueError("Wert ist keine Zahl")
    if not math.isfinite(v):
        raise ValueError("Wert ist nicht endlich")
    return float(v)


def residual(x, y, b, a):
    """OLS y = alpha + beta*x auf vergangenen Renditen; Rückgabe (beta, a - beta*b)."""
    try:
        xs = [_num(v) for v in x]
        ys = [_num(v) for v in y]
    except TypeError:
        raise ValueError("x und y müssen Listen sein")
    b = _num(b)
    a = _num(a)
    n = len(xs)
    if n < 2 or len(ys) != n:
        raise ValueError("x und y brauchen gleiche Länge >= 2")
    mx = math.fsum(xs) / n
    my = math.fsum(ys) / n
    sxx = math.fsum((v - mx) ** 2 for v in xs)
    if sxx == 0.0:
        raise ValueError("Varianz von x ist null")
    sxy = math.fsum((u - mx) * (v - my) for u, v in zip(xs, ys))
    beta = sxy / sxx
    if not math.isfinite(beta):
        raise ValueError("Steigung nicht endlich")
    return beta, a - beta * b
