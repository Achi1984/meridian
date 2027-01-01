"""Isolated per-unit stress-boundary reference."""


def breach(entry, adverse, carry, side, bp, leverage):
    """Return whether remaining margin reaches the 1% adverse-price buffer.

    Positive carry costs a long and benefits a short. Costs are in basis
    points per side, charged on the entry and adverse prices.
    """
    remaining = (entry / leverage + side * (adverse - entry) - side * carry
                 - (entry + adverse) * bp / 10_000)
    return remaining <= adverse * 0.01
