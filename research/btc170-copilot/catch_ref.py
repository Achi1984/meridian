"""Independent, offline catch-up signal."""

from decimal import Decimal, InvalidOperation


def _number(value, positive=False):
    try:
        number = Decimal(value) if type(value) is int else Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise ValueError("invalid number") from exc
    if not number.is_finite() or number < 0 or (positive and number == 0):
        raise ValueError("number outside allowed range")
    return number


def _sum_sign(terms):
    """Compare a weighted sum of nonnegative decimals using sparse base-10 carries."""
    digits = {}
    for number, factor in terms:
        _, coefficient, exponent = number.as_tuple()
        for offset, digit in enumerate(reversed(coefficient)):
            position = exponent + offset
            digits[position] = digits.get(position, 0) + factor * digit

    carry = 0
    nonzero = False
    last = None
    for position in sorted(digits):
        if last is not None:
            gap = position - last - 1
            while gap and carry not in (0, -1):
                carry, digit = divmod(carry, 10)
                nonzero |= digit != 0
                gap -= 1
            if gap and carry == -1:
                nonzero = True
        carry, digit = divmod(carry + digits[position], 10)
        nonzero |= digit != 0
        last = position
    return -1 if carry < 0 else 1 if carry > 0 or nonzero else 0


def catchup(opening, close, volume, previous):
    if not isinstance(previous, list) or len(previous) != 60:
        raise ValueError("previous must contain exactly 60 volumes")
    opening = _number(opening, positive=True)
    close = _number(close, positive=True)
    volume = _number(volume)
    history = sorted(_number(value) for value in previous)

    return (
        opening < close
        and _sum_sign(((close, 10000), (opening, -10007))) <= 0
        and volume > 0
        and _sum_sign(((volume, 2), (history[29], -1), (history[30], -1))) >= 0
    )
