from fractions import Fraction
from numbers import Number


_CUTOFF_MS = 1796083200000


def peak(rows):
    """Return the exact peak nominal over half-open position intervals.

    Float notionals are represented by their exact binary values.
    """
    events = {}
    for entry_ms, exit_ms, nominal in rows:
        try:
            valid_interval = 0 <= entry_ms < exit_ms < _CUTOFF_MS
        except TypeError as exc:
            raise ValueError("invalid interval") from exc
        if not valid_interval:
            raise ValueError("invalid interval")
        if not isinstance(nominal, Number) or isinstance(nominal, bool):
            raise ValueError("nominal must be a finite positive number")
        try:
            amount = Fraction(nominal)
        except (TypeError, ValueError, OverflowError, ZeroDivisionError) as exc:
            raise ValueError("nominal must be a finite positive number") from exc
        if amount <= 0:
            raise ValueError("nominal must be a finite positive number")
        events[entry_ms] = events.get(entry_ms, 0) + amount
        events[exit_ms] = events.get(exit_ms, 0) - amount

    active = maximum = 0
    for timestamp in sorted(events):
        active += events[timestamp]
        maximum = max(maximum, active)
    return maximum
