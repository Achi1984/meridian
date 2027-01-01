"""Offline reference for sizing a long position in whole units."""

from decimal import Decimal, InvalidOperation
from fractions import Fraction
from typing import Union


Number = Union[int, float, Decimal]

MAX_ADJUSTED_EXPONENT = 300
MAX_DECIMAL_DIGITS = 1000
RISK_FRACTION = Fraction(5, 1000)
NOTIONAL_FRACTION = Fraction(30, 100)
DAILY_LOSS_LIMIT = Fraction(1, 100)
DRAWDOWN_LIMIT = Fraction(10, 100)
ONE = Fraction(1)
ZERO = Fraction(0)


def _decimal(value: Number, name: str) -> Decimal:
    if isinstance(value, bool) or not isinstance(value, (int, float, Decimal)):
        raise ValueError(f"{name} must be a finite number")
    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise ValueError(f"{name} must be a finite number") from None
    if not result.is_finite():
        raise ValueError(f"{name} must be a finite number")
    parts = result.as_tuple()
    if (
        abs(result.adjusted()) > MAX_ADJUSTED_EXPONENT
        or len(parts.digits) > MAX_DECIMAL_DIGITS
    ):
        raise ValueError(f"{name} is outside supported precision")
    return result


def long_position_size(
    equity: Number,
    entry_price: Number,
    stop_price: Number,
    cost_per_unit: Number,
    daily_loss_fraction: Number,
    drawdown_fraction: Number,
    has_open_position: bool = False,
) -> int:
    """Return whole units, or zero when an entry gate blocks a new position.

    Loss and drawdown inputs are non-negative fractions (for example, 0.01
    means 1%). Invalid values raise ValueError. This function is a research
    reference only and does not place or manage orders. Finite decimal inputs
    are limited to adjusted exponents from -300 through 300 and 1,000
    coefficient digits to keep exact arithmetic bounded.
    """
    equity_value = Fraction(_decimal(equity, "equity"))
    entry = Fraction(_decimal(entry_price, "entry_price"))
    stop = Fraction(_decimal(stop_price, "stop_price"))
    cost = Fraction(_decimal(cost_per_unit, "cost_per_unit"))
    daily_loss = Fraction(_decimal(daily_loss_fraction, "daily_loss_fraction"))
    drawdown = Fraction(_decimal(drawdown_fraction, "drawdown_fraction"))

    if not isinstance(has_open_position, bool):
        raise ValueError("has_open_position must be a boolean")
    if equity_value <= ZERO:
        raise ValueError("equity must be positive")
    if entry <= ZERO:
        raise ValueError("entry_price must be positive")
    if stop <= ZERO or stop >= entry:
        raise ValueError("stop_price must be positive and below entry_price")
    if cost < ZERO:
        raise ValueError("cost_per_unit must be non-negative")
    if not ZERO <= daily_loss <= ONE:
        raise ValueError("daily_loss_fraction must be between 0 and 1")
    if not ZERO <= drawdown <= ONE:
        raise ValueError("drawdown_fraction must be between 0 and 1")

    if (
        has_open_position
        or daily_loss >= DAILY_LOSS_LIMIT
        or drawdown >= DRAWDOWN_LIMIT
    ):
        return 0

    risk_per_unit = entry - stop + cost
    risk_budget = equity_value * RISK_FRACTION
    notional_limit = equity_value * NOTIONAL_FRACTION
    risk_units = risk_budget // risk_per_unit
    notional_units = notional_limit // entry
    return min(risk_units, notional_units)
