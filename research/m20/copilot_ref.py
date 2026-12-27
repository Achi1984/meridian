import math


def net(gross, turnover, funding, bps):
    """Return net in gross units; turnover and funding use the same units.

    Positive funding is received, negative funding is paid.
    """
    for name, value in (
        ("gross", gross),
        ("turnover", turnover),
        ("funding", funding),
        ("bps", bps),
    ):
        if not math.isfinite(value):
            raise ValueError(f"{name} must be finite")
    if turnover < 0 or bps < 0:
        raise ValueError("turnover and bps must be nonnegative")
    return gross + funding - turnover * bps / 10000

