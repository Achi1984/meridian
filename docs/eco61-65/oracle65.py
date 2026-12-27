"""Independent synthetic buy-side IOC reference for valid integer inputs."""
from fractions import Fraction
from math import ceil


def oracle(budget, request, limit, max_bp, actual_bp, asks):
    """Return planned lots, filled lots, notional and fees in micro-USDT."""
    tick_price = 10  # micro-USDT per ALGO
    lot_size = 10    # ALGO per lot

    def lot_at(ticks, rate):
        value = lot_size * ticks * tick_price
        return value, ceil(Fraction(rate, 10_000) * value)

    # Search feasible integer lots using worst-case, per-lot rounded cost.
    ceiling = sum(lot_at(limit, max_bp))
    low, high = 0, request + 1
    while low + 1 < high:
        n = (high + low) // 2
        if n * ceiling <= budget:
            low = n
        else:
            high = n

    planned = low
    filled = notional = fees = 0
    for ticks, available in asks:
        if ticks > limit or filled == planned:
            break
        count = min(available, planned - filled)
        value, charge = lot_at(ticks, actual_bp)
        filled += count
        notional += count * value
        fees += count * charge

    if not (0 <= filled <= planned <= request and
            notional + fees <= planned * ceiling <= budget):
        raise ArithmeticError("inconsistent synthetic allocation")
    return planned, filled, notional, fees
