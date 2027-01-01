"""Independent 28-day portfolio volatility scaling reference."""

import itertools
import math
import numbers
import statistics


def scale(returns):
    """Return a down-only scale targeting 20% annualized sample volatility.

    Accept exactly 28 finite real daily returns. Invalid input raises ValueError.
    """
    try:
        values = list(itertools.islice(iter(returns), 29))
    except TypeError as exc:
        raise ValueError("returns must be an iterable of 28 finite real numbers") from exc
    if len(values) != 28:
        raise ValueError("returns must contain exactly 28 values")

    converted = []
    for value in values:
        if isinstance(value, bool) or not isinstance(value, numbers.Real):
            raise ValueError("returns must contain only finite real numbers")
        try:
            value = float(value)
        except OverflowError as exc:
            raise ValueError("returns must contain only finite real numbers") from exc
        if not math.isfinite(value):
            raise ValueError("returns must contain only finite real numbers")
        converted.append(value)

    daily_target = 0.20 / math.sqrt(365)
    try:
        deviation = statistics.stdev(converted)
    except OverflowError:
        magnitude = max(map(abs, converted))
        deviation = statistics.stdev(value / magnitude for value in converted)
        return (daily_target / magnitude) / deviation
    if deviation <= daily_target:
        return 1.0
    return daily_target / deviation
