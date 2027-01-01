"""Offline reference statistics for paired weekly profits."""

import math
from numbers import Rational, Real


def stats(a, b):
    """Return loss counts and paired sums for negative weeks in ``a``."""
    if not isinstance(a, list) or not isinstance(b, list) or not a or len(a) != len(b):
        raise ValueError("expected nonempty lists of equal length")

    for value in a + b:
        if (
            isinstance(value, bool)
            or not isinstance(value, Real)
            or (not isinstance(value, Rational) and not math.isfinite(value))
        ):
            raise ValueError("weekly profits must be finite real numbers")

    negative = [index for index, value in enumerate(a) if value < 0]
    worst = sorted(negative, key=lambda index: (a[index], index))[:5]
    return (
        len(negative),
        sum(b[index] < 0 for index in negative),
        sum(b[index] for index in negative),
        sum(b[index] for index in worst),
    )
