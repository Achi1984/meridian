"""Passive buy-and-hold reference, independent of trading systems."""

from math import isfinite
from numbers import Number


def _number(value):
    if isinstance(value, bool) or not isinstance(value, Number):
        raise ValueError("values must be finite numbers")
    try:
        value = float(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("values must be finite numbers") from exc
    if not isfinite(value):
        raise ValueError("values must be finite numbers")
    return value


def hold(prices, fraction, fee):
    """Return one value per price, marking the last value after liquidation.

    The purchase budget includes its fee; cash outside that budget is idle.
    Intermediate values mark the holding at the day's price without exit fees.
    """
    prices = [_number(price) for price in prices]
    fraction, fee = _number(fraction), _number(fee)
    if len(prices) < 2 or any(price <= 0 for price in prices):
        raise ValueError("at least two positive prices are required")
    if not 0 <= fraction <= 1 or not 0 <= fee < 1:
        raise ValueError("fraction or fee out of range")

    cash = 1000 * (1 - fraction)
    purchase = 1000 * fraction / (1 + fee)
    if not purchase:
        return [cash] * len(prices)
    values = [cash + purchase * (price / prices[0]) for price in prices]
    values[-1] = cash + purchase * (prices[-1] / prices[0]) * (1 - fee)
    return values
