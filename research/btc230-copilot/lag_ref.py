"""Independent reference for current and one-day-old BTC phases."""

from fractions import Fraction


def flags(opens):
    """Compare each of the last two opens with its own inclusive 200-day mean."""
    def phase(window):
        if len(window) < 200:
            return None
        total = sum(Fraction.from_float(value) for value in window)
        return Fraction.from_float(window[-1]) * 200 > total

    return phase(opens[-200:]), phase(opens[-201:-1])
