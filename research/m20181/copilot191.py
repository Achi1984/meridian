from decimal import Decimal
from fractions import Fraction
from numbers import Real


def bounds(values, k):
    """Return exact smallest, uniform expected, and largest sums for k fills.

    The results are Fractions; floating-point inputs retain their exact binary
    values. These selection bounds do not estimate actual fill probabilities.
    """
    if isinstance(k, bool) or not isinstance(k, int):
        raise ValueError("k must be an integer")

    try:
        iterator = iter(values)
    except TypeError as exc:
        raise ValueError("values must be an iterable of finite numbers") from exc

    converted = []
    for value in iterator:
        if isinstance(value, bool) or not isinstance(value, (Real, Decimal)):
            raise ValueError("values must contain only finite numbers")
        try:
            converted.append(Fraction(value))
        except (ValueError, OverflowError, TypeError) as exc:
            raise ValueError("values must contain only finite numbers") from exc

    if not 0 <= k <= len(converted):
        raise ValueError("k must be between zero and the number of values")
    if k == 0:
        return (Fraction(0), Fraction(0), Fraction(0))

    ordered = sorted(converted)
    expected = sum(ordered, Fraction(0)) * k / len(ordered)
    return sum(ordered[:k], Fraction(0)), expected, sum(ordered[-k:], Fraction(0))
