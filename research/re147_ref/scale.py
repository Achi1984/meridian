import math
import statistics
from numbers import Real
from decimal import Decimal


_ALLOWED_Q = (0.25, 0.5, 0.75, 1)
_RETURN_COUNT = 63
_ANNUAL_VOLATILITY_TARGET = 0.10
_TRADING_DAYS_PER_YEAR = 252


def scale(q, returns):
    if isinstance(q, bool) or not isinstance(q, (Real, Decimal)) or q not in _ALLOWED_Q:
        raise ValueError("q must be one of 0.25, 0.5, 0.75, or 1")
    if not isinstance(returns, list) or len(returns) != _RETURN_COUNT:
        raise ValueError("returns must be a list of exactly 63 daily returns")
    if any(isinstance(value, bool) or not isinstance(value, (Real, Decimal)) for value in returns):
        raise ValueError("returns must contain finite numeric values")

    try:
        values = [float(value) for value in returns]
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("returns must contain finite numeric values") from exc
    if any(not math.isfinite(value) for value in values):
        raise ValueError("returns must contain finite numeric values")

    volatility = statistics.stdev(values)
    if volatility == 0:
        return float(q)

    annualized_volatility = volatility * math.sqrt(_TRADING_DAYS_PER_YEAR)
    return float(q) * min(1.0, _ANNUAL_VOLATILITY_TARGET / annualized_volatility)
