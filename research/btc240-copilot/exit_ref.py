"""Independent, offline BTC exit-time reference."""

import math
from fractions import Fraction


def minutes(prices):
    """Return the first 15-minute interval with a 1% drop, or 120."""
    prices = tuple(prices)
    if len(prices) != 8:
        raise ValueError("exactly eight prices are required")
    if any(not isinstance(price, float) for price in prices):
        raise TypeError("prices must be floats")
    if any(not math.isfinite(price) or price <= 0 for price in prices):
        raise ValueError("prices must be positive and finite")

    threshold = 99 * Fraction(prices[0])
    for index, price in enumerate(prices[1:], 1):
        if 100 * Fraction(price) <= threshold:
            return index * 15
    return 120
