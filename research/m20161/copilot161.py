from decimal import Decimal
from fractions import Fraction
from numbers import Real


def effects(n0, m0, n1, m1):
    """Return exact Fraction effects; counts must be positive integers.

    Float means are interpreted as their exact binary values.
    """
    for count in (n0, n1):
        if isinstance(count, bool) or not isinstance(count, int) or count <= 0:
            raise ValueError("trade counts must be positive integers")

    means = []
    for mean in (m0, m1):
        if isinstance(mean, bool) or not isinstance(mean, (Real, Decimal)):
            raise ValueError("means must be finite real numbers")
        try:
            value = Fraction(mean)
        except (OverflowError, TypeError, ValueError):
            raise ValueError("means must be finite real numbers") from None
        means.append(value)

    m0, m1 = means
    return (n1 - n0) * (m0 + m1) / 2, (n0 + n1) * (m1 - m0) / 2
