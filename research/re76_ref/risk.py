"""RE76 reference risk comparison for daily returns."""

import math
from numbers import Number
from statistics import stdev


def _volatility(series):
    largest = max(map(abs, series))
    if largest == 0:
        return 0.0, 0
    _, scale = math.frexp(largest)
    scaled = [math.ldexp(value, -scale) for value in series]
    mantissa, exponent = math.frexp(stdev(scaled))
    return mantissa, exponent + scale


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

    numerator, numerator_exp = _volatility(returns[0])
    denominator, denominator_exp = _volatility(returns[1])
    if denominator == 0:
        raise ValueError("denominator volatility must be nonzero")
    if numerator == 0:
        return 0.0
    if numerator_exp > denominator_exp:
        return 1.0
    return min(1.0, math.ldexp(numerator / denominator,
                               numerator_exp - denominator_exp))
