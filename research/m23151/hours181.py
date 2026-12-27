"""Capital-hours and peak concurrent capital for synthetic position intervals."""

from decimal import Decimal
from fractions import Fraction
from numbers import Real


def usage(rows):
    """Return exact USDT-hours and peak USDT for a list of position tuples."""
    if not isinstance(rows, list):
        raise ValueError("rows must be a list")

    events = []
    capital_hours = Fraction(0)
    for row in rows:
        if not isinstance(row, tuple) or len(row) != 3:
            raise ValueError("each row must be an (entry, exit, amount) tuple")
        entry, exit_, amount = row
        if (isinstance(entry, bool) or isinstance(exit_, bool)
                or not isinstance(entry, int) or not isinstance(exit_, int)
                or entry <= 0 or entry >= exit_):
            raise ValueError("timestamps must be positive integers with entry < exit")
        if isinstance(amount, bool) or not isinstance(amount, (Real, Decimal)):
            raise ValueError("amount must be a positive finite number")
        try:
            amount = Fraction(amount)
        except (ValueError, OverflowError, TypeError, ZeroDivisionError) as exc:
            raise ValueError("amount must be a positive finite number") from exc
        if amount <= 0:
            raise ValueError("amount must be a positive finite number")

        capital_hours += amount * (exit_ - entry) / 3_600_000
        events.append((entry, 1, amount))
        events.append((exit_, 0, -amount))

    bound = peak = Fraction(0)
    for _, _, change in sorted(events):
        bound += change
        peak = max(peak, bound)
    return capital_hours, peak
