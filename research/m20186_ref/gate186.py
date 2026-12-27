"""M20.186: unabhängige Prüfung der Kostenhürde (nur stdlib, exakte Arithmetik)."""
from fractions import Fraction
from math import isfinite

N_PRICES = 21
VALID_BP = (7, 14)


def _price(p):
    if isinstance(p, bool) or not isinstance(p, (int, float, Fraction)):
        return None
    if isinstance(p, float) and not isfinite(p):
        return None
    f = Fraction(p)
    return f if f > 0 else None


def allow(prices, bp):
    """True genau wenn der Mittelwert der 20 einfachen Tagesrenditen > 2*bp/10000."""
    try:
        if isinstance(bp, bool) or not isinstance(bp, int) or bp not in VALID_BP:
            return False
        if isinstance(prices, (str, bytes)) or len(prices) != N_PRICES:
            return False
        p = [_price(x) for x in prices]
    except (TypeError, ValueError, OverflowError):
        return False
    if any(x is None for x in p):
        return False
    mean = sum(p[i + 1] / p[i] - 1 for i in range(N_PRICES - 1)) / (N_PRICES - 1)
    return mean > Fraction(2 * bp, 10000)
