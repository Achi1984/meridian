"""Independent daily-open BTC breakout signal reference."""

import math


def signals(prices, first, last):
    """Return (index, side) for 20-open breakouts in the inclusive range."""
    if not isinstance(first, int) or isinstance(first, bool):
        raise ValueError("first must be an integer")
    if not isinstance(last, int) or isinstance(last, bool):
        raise ValueError("last must be an integer")
    if first < 20 or last < first or last + 4 >= len(prices):
        raise ValueError("invalid signal range")
    if any(not math.isfinite(price) or price <= 0 for price in prices):
        raise ValueError("prices must be positive and finite")

    result = []
    next_signal = first
    for i in range(first, last + 1):
        if i < next_signal:
            continue
        previous = prices[i - 20:i]
        if prices[i] > max(previous):
            result.append((i, 1))
            next_signal = i + 4
        elif prices[i] < min(previous):
            result.append((i, -1))
            next_signal = i + 4
    return result
