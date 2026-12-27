"""Offline reference for the M21.71 volatility risk budget."""

from collections.abc import Sequence
from decimal import Decimal
from math import isinf
from numbers import Real


def weights(eff, vol):
    """Return four weights for inputs already in alphabetical market order."""
    for values, lower, upper in ((eff, -1, 1), (vol, 0, float("inf"))):
        if not isinstance(values, Sequence) or len(values) != 4:
            raise ValueError("expected a sequence of four numbers")
        for value in values:
            if isinstance(value, bool) or not isinstance(value, (Real, Decimal)):
                raise ValueError("expected finite real numbers")
            try:
                valid = -float("inf") < value < float("inf") and lower <= value <= upper
            except ArithmeticError:
                valid = False
            if not valid:
                raise ValueError("number outside permitted range")

    winner = max(range(4), key=eff.__getitem__)
    result = [0.0] * 4
    if eff[winner] > 0 and vol[winner] > 0:
        if vol[winner] <= 0.1:
            result[winner] = 1.0
        else:
            try:
                volatility = float(vol[winner])
            except OverflowError:
                volatility = float("inf")
            if isinf(volatility):
                result[winner] = 0.1 * float(1 / vol[winner])
            else:
                result[winner] = 0.1 / volatility
    return tuple(result)
