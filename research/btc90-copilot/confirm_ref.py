"""Isolated reference for BTC breakout and taker-volume confirmation."""

import math
from fractions import Fraction


def confirm(side, threshold, price, quote, buy):
    """Confirm a strict price breakout and taker imbalance in signal direction."""
    if isinstance(side, bool) or side not in (-1, 1):
        raise ValueError("side must be -1 or 1")
    values = (threshold, price, quote, buy)
    if any(isinstance(value, bool) or
           not (isinstance(value, int) or math.isfinite(value))
           for value in values):
        raise ValueError("inputs must be finite numbers")
    if threshold <= 0 or price <= 0 or quote <= 0 or not 0 <= buy <= quote:
        raise ValueError("invalid price or volume")

    imbalance = 2 * Fraction(buy) - Fraction(quote)
    if side == 1:
        return price > threshold and imbalance > 0
    return price < threshold and imbalance < 0
