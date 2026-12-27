from fractions import Fraction
from numbers import Number


def drawdown(values):
    if not isinstance(values, list) or not values:
        raise ValueError("values must be a non-empty list")

    peak = None
    maximum = Fraction(0)
    for value in values:
        if isinstance(value, bool) or not isinstance(value, Number):
            raise ValueError("account values must be positive finite numbers")
        try:
            value = Fraction(value)
        except (TypeError, ValueError, OverflowError) as exc:
            raise ValueError("account values must be positive finite numbers") from exc
        if value <= 0:
            raise ValueError("account values must be positive finite numbers")
        if peak is None or value > peak:
            peak = value
        else:
            maximum = max(maximum, (peak - value) / peak)

    return float(maximum * 100)
