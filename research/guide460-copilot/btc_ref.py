"""BTC phase from the change over seven days."""

from fractions import Fraction


def state(prior, current):
    prior = Fraction(prior)
    current = Fraction(current)
    if 100 * current < 98 * prior:
        return -1
    if 100 * current > 102 * prior:
        return 1
    return 0
