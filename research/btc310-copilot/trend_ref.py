"""Isolated reference calculation for 20-day trend and acceleration."""

import math
import statistics


def trend(opens, side):
    """Return sample volatility, signed trend strength, and signed acceleration."""
    if len(opens) != 21:
        raise ValueError("expected 21 daily opens")
    if isinstance(side, bool) or side not in (-1, 1):
        raise ValueError("side must be +1 or -1")
    if any(not math.isfinite(price) or price <= 0 for price in opens):
        raise ValueError("daily opens must be positive and finite")

    returns = []
    for previous, current in zip(opens, opens[1:]):
        ratio = current / previous
        if 0.5 <= ratio <= 2:
            returns.append(math.log1p((current - previous) / previous))
        else:
            returns.append(math.log(current) - math.log(previous))

    volatility = statistics.stdev(returns)
    if volatility == 0:
        raise ValueError("zero volatility")
    first = math.fsum(returns[:10])
    last = math.fsum(returns[10:])
    return volatility, side * (first + last) / (volatility * math.sqrt(20)), side * (last - first)
