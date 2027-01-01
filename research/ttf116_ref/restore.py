import math
from numbers import Real


def restore(cash: float, price: float, fee_bps: float) -> float:
    values = (cash, price, fee_bps)
    converted = []
    for value in values:
        if isinstance(value, bool) or not isinstance(value, Real):
            raise ValueError("cash, price, and fee_bps must be finite numbers")
        try:
            number = float(value)
        except (OverflowError, TypeError, ValueError):
            raise ValueError("cash, price, and fee_bps must be finite numbers") from None
        if not math.isfinite(number):
            raise ValueError("cash, price, and fee_bps must be finite numbers")
        converted.append(number)

    cash, price, fee_bps = converted
    if cash < 0 or price <= 0 or fee_bps < 0:
        raise ValueError("cash and fee_bps must be nonnegative and price must be positive")

    quantity = cash / price / (1 + fee_bps / 10_000)
    if not math.isfinite(quantity):
        raise ValueError("restored quantity must be finite")
    return quantity
