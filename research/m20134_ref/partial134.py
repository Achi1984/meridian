"""Reference calculation for a partial early exit."""

import math
from numbers import Number


def pnl(size, early, regular, fraction):
    """Return notional size times weighted net decimal returns (0.10 means 10%).

    The returns already include costs. Floating-point results may overflow.
    """
    values = (size, early, regular, fraction)
    if any(isinstance(value, bool) or not isinstance(value, Number) for value in values):
        raise ValueError("inputs must be finite real numbers")
    try:
        size, early, regular, fraction = (float(value) for value in values)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("inputs must be finite real numbers") from exc
    if not all(math.isfinite(value) for value in (size, early, regular, fraction)):
        raise ValueError("inputs must be finite real numbers")
    if values[3] not in (0, 0.5, 1):
        raise ValueError("fraction must be 0, 0.5, or 1")
    if size <= 0:
        raise ValueError("size must be positive")
    return size * (fraction * early + (1 - fraction) * regular)
