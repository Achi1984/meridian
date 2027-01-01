"""Kelly-Referenz QT268 (#3555): isolierte Forschung, nur Standardbibliothek."""
import math

MIN_OBS = 30
CAP = 0.01
ITERATIONS = 100


def _derivative(returns, f):
    """Ableitung des mittleren Logwachstums nach f; -inf bei Totalverlust."""
    total = 0.0
    for r in returns:
        d = 1.0 + f * r
        if d <= 0.0:
            return -math.inf
        total += r / d
    return total / len(returns)


def weight(returns):
    """Gewicht je isolierter Margin aus Dezimalrenditen (endlich, >= -1)."""
    rs = list(returns)
    for r in rs:
        if not isinstance(r, (int, float)) or isinstance(r, bool) or not math.isfinite(r) or r < -1.0:
            raise ValueError("Renditen müssen endlich und >= -1 sein")
    n = len(rs)
    if n < MIN_OBS or math.fsum(rs) / n <= 0.0:
        return 0.0
    if _derivative(rs, 1.0) >= 0.0:
        f = 1.0
    else:
        lo, hi = 0.0, 1.0  # Ableitung bei lo > 0, bei hi < 0
        for _ in range(ITERATIONS):
            mid = (lo + hi) / 2.0
            if _derivative(rs, mid) > 0.0:
                lo = mid
            else:
                hi = mid
        f = (lo + hi) / 2.0
    return min(CAP, f / 4.0 * n / (n + MIN_OBS))
