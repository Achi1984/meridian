"""Independent correlation of simple returns from 97 closing prices."""

from fractions import Fraction
from math import fsum, sqrt


def _centered_returns(closes):
    try:
        prices = list(closes)
    except TypeError as exc:
        raise ValueError("closing prices must be iterable") from exc
    if len(prices) != 97:
        raise ValueError("exactly 97 closing prices are required")

    try:
        if any(isinstance(price, (bool, str, bytes)) for price in prices):
            raise ValueError("closing prices must be numeric")
        prices = [Fraction(price) for price in prices]
    except (TypeError, ValueError, OverflowError, ZeroDivisionError) as exc:
        raise ValueError("closing prices must be positive and finite") from exc
    if any(price <= 0 for price in prices):
        raise ValueError("closing prices must be positive and finite")

    returns = [current / previous - 1 for previous, current in zip(prices, prices[1:])]
    mean = sum(returns, Fraction()) / len(returns)
    centered = [value - mean for value in returns]
    scale = max(map(abs, centered))
    if not scale:
        raise ValueError("return variance must be nonzero")
    return [float(value / scale) for value in centered]


def corr(a, b):
    """Return Pearson correlation of the 96 simple returns of two price series."""
    x = _centered_returns(a)
    y = _centered_returns(b)
    numerator = fsum(left * right for left, right in zip(x, y))
    denominator = sqrt(fsum(value * value for value in x) * fsum(value * value for value in y))
    return max(-1.0, min(1.0, numerator / denominator))
