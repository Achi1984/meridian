"""BTC phase from the change over seven days."""

from fractions import Fraction


def state(prior, current):
    """Compare positive prices from seven days ago and now, without rounding.

    Float inputs are compared as their exact binary values.
    """
    prior = Fraction(prior)
    current = Fraction(current)
    if 100 * current < 98 * prior:
        return -1
    if 100 * current > 102 * prior:
        return 1
    return 0
