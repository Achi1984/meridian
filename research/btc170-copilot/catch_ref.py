"""Independent, offline catch-up signal."""

from decimal import Decimal, InvalidOperation
from fractions import Fraction


def _number(value, positive=False):
    try:
        number = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise ValueError("invalid number") from exc
    if not number.is_finite() or number < 0 or (positive and number == 0):
        raise ValueError("number outside allowed range")
    return number


def catchup(opening, close, volume, previous):
    if not isinstance(previous, list) or len(previous) != 60:
        raise ValueError("previous must contain exactly 60 volumes")
    opening = _number(opening, positive=True)
    close = _number(close, positive=True)
    volume = _number(volume)
    history = sorted(_number(value) for value in previous)

    return (
        opening < close
        and Fraction(close) <= Fraction(opening) * Fraction(10007, 10000)
        and volume > 0
        and 2 * Fraction(volume) >= Fraction(history[29]) + Fraction(history[30])
    )
