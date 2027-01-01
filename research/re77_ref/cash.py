import math


def interest(balance, rate, days):
    """Return simple ACT/365 cash interest in USD, without rounding."""
    if not math.isfinite(balance) or balance < 0:
        raise ValueError("balance must be finite and nonnegative")
    if not math.isfinite(rate):
        raise ValueError("rate must be finite")
    if isinstance(days, bool) or not isinstance(days, int) or days < 0:
        raise ValueError("days must be a nonnegative integer")

    return balance * (max(rate - 0.5, 0) / 100) * days / 365
