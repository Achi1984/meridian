from decimal import Decimal
from fractions import Fraction
from itertools import islice
from math import isfinite
from numbers import Rational


def rising(volumes):
    """Compare the two five-minute windows preceding the signal minute."""
    try:
        values = list(islice(volumes, 12))
    except TypeError as exc:
        raise ValueError("volumes must contain exactly 11 numbers") from exc
    if len(values) != 11:
        raise ValueError("volumes must contain exactly 11 numbers")

    for value in values:
        if (
            isinstance(value, bool)
            or not isinstance(value, (Rational, float, Decimal))
            or (isinstance(value, float) and not isfinite(value))
            or (isinstance(value, Decimal) and not value.is_finite())
            or value < 0
        ):
            raise ValueError("volumes must be nonnegative finite numbers")

    exact = [Fraction(value) for value in values[:10]]
    return sum(exact[5:10]) > sum(exact[:5])
