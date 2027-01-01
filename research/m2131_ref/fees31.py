"""Portfolio rebalance costs for BTC, GLD, QQQ and SPY, in USD."""

from collections.abc import Sequence
from decimal import Decimal
from fractions import Fraction
from numbers import Real


def _notionals(values):
    if not isinstance(values, Sequence) or isinstance(values, (str, bytes)) or len(values) != 4:
        raise ValueError("notionals must be a sequence of four numbers")
    result = []
    for value in values:
        if isinstance(value, bool) or not isinstance(value, (Real, Decimal)):
            raise ValueError("notionals must be nonnegative finite numbers")
        try:
            number = Fraction(str(value)) if isinstance(value, float) else Fraction(value)
        except (OverflowError, ValueError, ZeroDivisionError):
            raise ValueError("notionals must be nonnegative finite numbers") from None
        if number < 0:
            raise ValueError("notionals must be nonnegative finite numbers")
        result.append(number)
    return result


def fees(before, after, mult):
    """Charge each absolute USD change above 1e-8, then apply mult.

    Float inputs use their decimal string values. The result is a float, or
    a Fraction when the total exceeds the range of a float.
    """
    if isinstance(mult, bool) or not isinstance(mult, (Real, Decimal)):
        raise ValueError("mult must be 1 or 2")
    try:
        multiplier = Fraction(mult)
    except (OverflowError, ValueError, ZeroDivisionError):
        raise ValueError("mult must be 1 or 2") from None
    if multiplier not in (1, 2):
        raise ValueError("mult must be 1 or 2")
    before = _notionals(before)
    after = _notionals(after)
    changes = [abs(end - start) for start, end in zip(before, after)]
    threshold = Fraction(1, 100000000)
    costs = changes[0] / 1000 if changes[0] > threshold else Fraction(0)
    costs += sum(change * Fraction(3, 10000) + Fraction(35, 100)
                 for change in changes[1:] if change > threshold)
    costs *= multiplier
    try:
        return float(costs)
    except OverflowError:
        return costs
