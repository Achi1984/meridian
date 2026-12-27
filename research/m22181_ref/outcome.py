"""Isolated 100 USDT long and short outcome calculation."""

import math
from fractions import Fraction
from numbers import Number


def net(entry, exit_price, funding, bp, side):
    """Return net USDT, with funding expressed as a long payment per unit."""
    values = (entry, exit_price, funding, bp, side)
    if any(isinstance(value, bool) or not isinstance(value, Number) for value in values):
        raise ValueError("inputs must be finite numbers")
    if bp not in (7, 14) or side not in (1, -1):
        raise ValueError("invalid outcome inputs")
    try:
        entry, exit_price, funding, bp, side = map(float, values)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("inputs must be finite numbers") from exc
    if (
        not all(map(math.isfinite, (entry, exit_price, funding, bp, side)))
        or entry <= 0
        or exit_price <= 0
    ):
        raise ValueError("invalid outcome inputs")
    entry, exit_price, funding = map(Fraction, (entry, exit_price, funding))
    result = 100 / entry * (
        int(side) * (exit_price - entry - funding)
        - (entry + exit_price) * int(bp) / 10000
    )
    try:
        return float(result)
    except OverflowError as exc:
        raise ValueError("outcome is not representable") from exc
