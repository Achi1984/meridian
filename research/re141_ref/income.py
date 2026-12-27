import math


def income(cash, rate, days):
    values = (cash, rate, days)
    if any(isinstance(value, bool) or not isinstance(value, (int, float))
           or not math.isfinite(value) for value in values):
        raise ValueError("cash, rate, and days must be finite numbers")
    if cash < 0 or days < 0:
        raise ValueError("cash and days must be nonnegative")

    full_rate = max(rate, 0)
    reduced_rate = max(rate - 0.50, 0)
    return (
        cash * full_rate * days / (100 * 365),
        cash * reduced_rate * days / (100 * 365),
    )
