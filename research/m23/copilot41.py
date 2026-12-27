"""Standalone volatility-budget sizing from completed daily closes."""

from decimal import Decimal, localcontext
from fractions import Fraction
from numbers import Number


def weight(prices):
    """Return the capped 10% annual volatility-target weight."""
    if not isinstance(prices, list) or len(prices) != 21:
        raise ValueError("prices must be a list of exactly 21 closes")

    closes = []
    for price in prices:
        if isinstance(price, bool) or not isinstance(price, Number):
            raise ValueError("prices must be positive finite numbers")
        try:
            close = Fraction(price)
        except (TypeError, ValueError, OverflowError, ZeroDivisionError) as exc:
            raise ValueError("prices must be positive finite numbers") from exc
        if close <= 0:
            raise ValueError("prices must be positive finite numbers")
        closes.append(close)

    returns = [current / previous - 1 for previous, current in zip(closes, closes[1:])]
    mean = sum(returns) / len(returns)
    annual_variance = sum((value - mean) ** 2 for value in returns) * 365 / 19
    if not annual_variance:
        return 0.0
    if annual_variance <= Fraction(1, 100):
        return 1.0

    with localcontext() as context:
        context.prec = 50
        variance = Decimal(annual_variance.numerator) / Decimal(annual_variance.denominator)
        return float(Decimal("0.10") / variance.sqrt())
