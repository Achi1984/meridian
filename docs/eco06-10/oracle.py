"""ECO08. Independent arithmetic check for synthetic depth snapshots only."""
from fractions import Fraction


def execute(side, quantity, levels, fee_bp):
    """Sum depth intervals intersecting [0, quantity), with no fee rounding."""
    if type(side) is not str or side not in ("buy", "sell"):
        raise ValueError("side")
    if type(quantity) is not int or quantity <= 0:
        raise ValueError("quantity")
    if type(fee_bp) is not int or not 0 <= fee_bp <= 10000:
        raise ValueError("fee_bp")
    if type(levels) is not tuple:
        raise ValueError("levels")
    direction = 1 if side == "buy" else -1
    previous = None
    depth = notional = 0
    for level in levels:
        if type(level) is not tuple or len(level) != 2 or any(
                type(x) is not int or x <= 0 for x in level):
            raise ValueError("level")
        price, size = level
        if previous is not None and (price - previous) * direction <= 0:
            raise ValueError("price order")
        previous = price
        end = depth + size
        notional += price * (min(end, quantity) - min(depth, quantity))
        depth = end
    return min(depth, quantity), notional, Fraction(notional * fee_bp, 10000)
