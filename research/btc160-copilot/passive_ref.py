from decimal import Decimal, ROUND_CEILING, ROUND_FLOOR


def passive(side, opening, low, high, tick):
    if side in (1, 'long'):
        factor, rounding = Decimal('0.9998'), ROUND_FLOOR
        extreme, is_long = Decimal(str(low)), True
    elif side in (-1, 'short'):
        factor, rounding = Decimal('1.0002'), ROUND_CEILING
        extreme, is_long = Decimal(str(high)), False
    else:
        raise ValueError('side must be long or short')

    step = Decimal(str(tick))
    if not step.is_finite() or step <= 0:
        raise ValueError('tick must be positive and finite')
    limit = (Decimal(str(opening)) * factor / step).to_integral_value(
        rounding=rounding) * step
    if (extreme < limit if is_long else extreme > limit):
        return float(limit)
    return None
