from math import isfinite


def flags(side, close, level, atr, volume, median_volume):
    if isinstance(side, bool) or not isinstance(side, (int, float)) or side not in (-1, 1):
        raise ValueError('side must be -1 or 1')
    for value in (close, level, atr, volume, median_volume):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError('values must be positive and finite')
        try:
            valid = isfinite(value) and value > 0
        except OverflowError:
            valid = False
        if not valid:
            raise ValueError('values must be positive and finite')
    return side * (close - level) >= 0.5 * atr, volume >= median_volume
