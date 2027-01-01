"""Independent daily long-position PnL reference."""

import math
from numbers import Number


def pnl(before, after, previous, execution, close, fees):
    """Return net daily PnL as a float for a single-direction net trade.

    Quantities and absolute fees must be nonnegative; all three prices must
    be positive, even on days without a trade. Inputs must be finite real
    numeric scalars representable as floats. The execution price represents
    the trade's single fill price or VWAP; mixed-side trades cannot be modeled.
    """
    values = (before, after, previous, execution, close, fees)
    if any(isinstance(value, bool) or not isinstance(value, Number) for value in values):
        raise ValueError("inputs must be real numeric scalars")
    try:
        before, after, previous, execution, close, fees = map(float, values)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("inputs must be real numeric scalars representable as floats") from exc
    if not all(map(math.isfinite, (before, after, previous, execution, close, fees))):
        raise ValueError("inputs must be finite")
    if before < 0 or after < 0 or fees < 0:
        raise ValueError("quantities and fees must be nonnegative")
    if previous <= 0 or execution <= 0 or close <= 0:
        raise ValueError("prices must be positive")

    result = before * (close - previous) + (after - before) * (close - execution) - fees
    if not math.isfinite(result):
        raise ValueError("PnL is not representable as a finite float")
    return result
