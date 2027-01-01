import math


def proxy(entry, exit, side, funding, bp):
    """Return net USDT PnL; positive funding is paid and bp applies per side."""
    if not math.isfinite(entry) or not math.isfinite(exit) or entry <= 0 or exit <= 0:
        raise ValueError("prices must be finite and positive")
    if side not in (1, -1):
        raise ValueError("side must be 1 or -1")

    quantity = 1000 / entry
    gross = side * quantity * (exit - entry)
    fees = quantity * (entry + exit) * bp / 10000
    return gross - fees - funding
