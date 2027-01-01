"""QT359 Portfolioabgleich (#3588): Referenzfunktion, nur isolierte Forschung."""
import math

MIN_BASKETS = 30
CAP = 0.01


def _returns(rows):
    out = []
    for row in rows:
        if isinstance(row, (str, bytes)) or len(row) != 3:
            raise ValueError("jede Zeile braucht genau drei Renditen")
        vals = []
        for v in row:
            if isinstance(v, bool) or not isinstance(v, (int, float)):
                raise ValueError("Rendite muss eine Zahl sein")
            if not math.isfinite(v) or v < -1:
                raise ValueError("Rendite muss endlich und >= -1 sein")
            vals.append(float(v))
        out.append(math.fsum(vals) / 3)
    return out


def _slope(rs, f):
    total = 0.0
    for r in rs:
        d = 1 + f * r
        if d <= 0:
            return -math.inf
        total += r / d
    return total / len(rs)


def fraction(rows):
    rs = _returns(rows)
    n = len(rs)
    if n < MIN_BASKETS or math.fsum(rs) / n <= 0:
        return 0.0
    if _slope(rs, 1.0) >= 0:
        f = 1.0
    else:
        lo, hi = 0.0, 1.0
        for _ in range(200):
            mid = (lo + hi) / 2
            if _slope(rs, mid) > 0:
                lo = mid
            else:
                hi = mid
        f = (lo + hi) / 2
    return min(CAP, f / 4 * n / (n + 30))
