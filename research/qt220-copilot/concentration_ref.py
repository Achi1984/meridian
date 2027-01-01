"""Independent concentration and cumulative drawdown reference."""

import math


def audit(values):
    """Audit finite, time-ordered net results, including the zero starting point."""
    values = list(values)
    if not values or not all(math.isfinite(value) for value in values):
        raise ValueError("values must be nonempty and finite")

    drawdown = maximum = 0
    for value in values:
        drawdown = max(0, drawdown - value)
        maximum = max(maximum, drawdown)

    return math.fsum(values), math.fsum(sorted(values)[:-3]), maximum
