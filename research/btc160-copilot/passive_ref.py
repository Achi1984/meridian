from decimal import Decimal, InvalidOperation, ROUND_CEILING, ROUND_FLOOR


def _finite_decimal(value, name):
    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(f'{name} must be finite') from exc
    if not result.is_finite():
        raise ValueError(f'{name} must be finite')
    return result


def passive(side, opening, low, high, tick):
    if side in (1, 'long'):
        factor, rounding = Decimal('0.9998'), ROUND_FLOOR
        extreme, is_long = _finite_decimal(low, 'low'), True
    elif side in (-1, 'short'):
        factor, rounding = Decimal('1.0002'), ROUND_CEILING
        extreme, is_long = _finite_decimal(high, 'high'), False
    else:
        raise ValueError('side must be long or short')

    step = _finite_decimal(tick, 'tick')
    opening = _finite_decimal(opening, 'opening')
    if step <= 0 or opening <= 0:
        raise ValueError('opening and tick must be positive')
    limit = (opening * factor / step).to_integral_value(
        rounding=rounding) * step
    if (extreme < limit if is_long else extreme > limit):
        return float(limit)
    return None
