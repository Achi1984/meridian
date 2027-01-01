"""Independent compounded loss-series and drawdown reference."""

from decimal import Decimal
from math import isfinite


def losses(returns):
    """Return (longest loss streak, relative peak drawdown, value from 1000).

    Returns are finite decimal fractions greater than -1; zero breaks a streak.
    Drawdown includes the initial equity of 1 in the running peak.
    """
    if not returns:
        raise ValueError("returns must not be empty")

    equity = peak = 1
    longest = streak = 0
    drawdown = 0
    for r in returns:
        finite = r.is_finite() if isinstance(r, Decimal) else isfinite(r)
        if not finite or r <= -1:
            raise ValueError("returns must be finite and greater than -1")
        streak = streak + 1 if r < 0 else 0
        longest = max(longest, streak)
        equity *= 1 + r
        peak = max(peak, equity)
        drawdown = max((peak - equity) / peak, drawdown)
    return longest, drawdown, 1000 * equity
