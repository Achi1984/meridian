"""Independent reference calculation for an equity curve's maximum drawdown."""

import math
from fractions import Fraction
from numbers import Real


def max_drawdown(equity_curve):
    """Return (negative fraction, peak index, trough index).

    The nonempty iterable includes the starting equity at index 0. Values must
    be finite, strictly positive real numbers convertible to positive finite
    floats; booleans are not accepted. Comparisons use the exact values of
    those floats. Ties retain the earliest peak and then the earliest trough.
    With no drawdown, both indices are 0.
    """
    peak = None
    peak_index = 0
    worst = Fraction(0)
    worst_peak = worst_trough = 0

    for index, value in enumerate(equity_curve):
        if isinstance(value, bool) or not isinstance(value, Real):
            raise TypeError("equity values must be real numbers")
        try:
            value = float(value)
        except OverflowError as exc:
            raise ValueError("equity values must be finite and positive") from exc
        if not math.isfinite(value) or value <= 0:
            raise ValueError("equity values must be finite and positive")
        if peak is None or value > peak:
            peak, peak_index = value, index
        drawdown = (Fraction(value) - Fraction(peak)) / Fraction(peak)
        if drawdown < worst:
            worst, worst_peak, worst_trough = drawdown, peak_index, index

    if peak is None:
        raise ValueError("equity curve must include starting equity")
    return float(worst), worst_peak, worst_trough
