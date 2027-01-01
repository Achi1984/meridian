"""Isolated reference settlement for a leveraged position."""

from math import isfinite


def settle(side, lev, fee, entry, exit, marks, carry):
    """Pair each mark with its carry; check execution with the final carry."""
    if not marks or len(marks) != len(carry):
        raise ValueError("marks and carry must be non-empty and equally long")
    if not all(isfinite(value) for value in (side, lev, fee, entry, exit, *marks, *carry)):
        raise ValueError("settlement inputs must be finite")

    def pnl(price, funding):
        return lev * (side * (price - entry - funding) - fee * (entry + price)) / entry

    def liquidated(price, funding):
        return 1 + pnl(price, funding) <= 0.005 * lev * price / entry

    if any(liquidated(price, funding) for price, funding in zip(marks, carry)):
        return -1.0
    if liquidated(exit, carry[-1]):
        return -1.0
    return pnl(exit, carry[-1])
