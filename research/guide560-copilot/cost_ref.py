"""Trade result including signed funding and separate execution costs in USDT."""


def split(side, entry, exit, funding, size, maker):
    """Return pre-cost result and costs; funding is signed USDT per coin.

    Size is the entry notional in USDT, and prices are USDT per coin.
    """
    quantity = size / entry
    result = quantity * (side * (exit - entry) + funding)
    costs = quantity * (entry * (0.0005 if maker else 0.0011) + exit * 0.0011)
    return result, costs
