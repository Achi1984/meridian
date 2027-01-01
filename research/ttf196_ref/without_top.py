"""Compound weekly returns after excluding the largest positive weeks."""

import math
from numbers import Real


def without_top(returns, n):
    """Return the compounded decimal return after removing up to n winners.

    Returns must be finite real numbers at least -1; n must be a nonnegative
    integer. Booleans are not accepted as returns or as n. The result is a
    float, and exactly min(n, number of winners) weeks are removed.
    """
    if isinstance(n, bool) or not isinstance(n, int) or n < 0:
        raise ValueError("n must be a nonnegative integer")

    weeks = []
    for value in returns:
        if isinstance(value, bool) or not isinstance(value, Real):
            raise ValueError("returns must be finite real numbers at least -1")
        try:
            value = float(value)
        except OverflowError as exc:
            raise ValueError("returns must be finite real numbers at least -1") from exc
        if not math.isfinite(value) or value < -1:
            raise ValueError("returns must be finite real numbers at least -1")
        weeks.append(value)

    winners = sorted(
        (i for i, value in enumerate(weeks) if value > 0),
        key=weeks.__getitem__,
        reverse=True,
    )
    removed = set(winners[:n])
    factors = [1 + value for i, value in enumerate(weeks) if i not in removed]
    if 0 in factors:
        return -1.0
    mantissa, exponent = 1.0, 0
    for factor in factors:
        part, shift = math.frexp(factor)
        mantissa, adjustment = math.frexp(mantissa * part)
        exponent += shift + adjustment
    if exponent > 1024:
        raise ValueError("compounded return is not finite")
    if exponent < -1074:
        return -1.0
    try:
        return math.ldexp(mantissa, exponent) - 1.0
    except OverflowError as exc:
        raise ValueError("compounded return is not finite") from exc
