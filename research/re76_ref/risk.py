"""RE76 reference risk comparison for daily returns."""

import math
from numbers import Number
from statistics import stdev


def weight(a, b):
    """Return the capped ratio of sample volatilities over the last 252 days."""
    if not isinstance(a, list) or not isinstance(b, list):
        raise ValueError("returns must be lists")
    if len(a) != len(b) or len(a) < 252:
        raise ValueError("returns must have equal lengths of at least 252")

    returns = []
    for series in (a, b):
        converted = []
        for value in series:
            if isinstance(value, bool) or not isinstance(value, Number):
                raise ValueError("returns must be finite numbers")
            try:
                number = float(value)
            except (TypeError, ValueError, OverflowError) as exc:
                raise ValueError("returns must be finite numbers") from exc
            if not math.isfinite(number):
                raise ValueError("returns must be finite numbers")
            converted.append(number)
        returns.append(converted[-252:])

    try:
        numerator = stdev(returns[0])
        denominator = stdev(returns[1])
    except OverflowError as exc:
        raise ValueError("return volatility is not finite") from exc
    if denominator == 0:
        raise ValueError("denominator volatility must be nonzero")
    return 1.0 if numerator >= denominator else numerator / denominator
