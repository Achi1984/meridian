"""Independent account-return reference for a single position."""


def returns(p, q, d, carry):
    """Return account returns at 7, 14 and 21 bp per side.

    Carry contains (price, funding rate) observations after entry through exit.
    A positive funding rate is paid by a long position.
    """
    if not p > 0 or not q > 0 or d not in (-1, 1):
        raise ValueError("prices must be positive and direction must be +1 or -1")

    quantity = (2 / 3) / p
    gross = d * quantity * (q - p)
    funding = d * quantity * sum(price * rate for price, rate in carry)
    turnover = quantity * (p + q)
    return tuple(gross - funding - turnover * bp / 10_000 for bp in (7, 14, 21))
