import math


def net(entry, exit_price, bps):
    """Return full-account spot return after the same fee on each side.

    The purchase notional plus its fee consumes the initial cash; the sale
    fee is charged on the sale proceeds. Prices must be positive and finite,
    and bps must be finite and in [0, 10000). Returns infinity if the net
    return exceeds the floating-point range.
    """
    if not math.isfinite(entry) or entry <= 0:
        raise ValueError("entry must be positive and finite")
    if not math.isfinite(exit_price) or exit_price <= 0:
        raise ValueError("exit_price must be positive and finite")
    if not math.isfinite(bps) or not 0 <= bps < 10000:
        raise ValueError("bps must be finite and in [0, 10000)")

    fee = bps / 10000
    factor = (1 - fee) / (1 + fee)
    ratio = exit_price / entry
    if math.isinf(ratio):
        ratio = (exit_price * factor) / entry
        return ratio - 1
    return ratio * factor - 1
