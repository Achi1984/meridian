from math import fsum


def net(p, q, d, carry, bp):
    if p <= 0 or q <= 0:
        raise ValueError("entry and exit prices must be positive")
    if d not in (-1, 1):
        raise ValueError("direction must be -1 or 1")
    if bp < 0:
        raise ValueError("basis-point costs must be non-negative")

    funding = fsum(-d * rate * price / p for price, rate in carry)
    trading = d * (q - p) / p
    fees = bp / 10_000 * (1 + q / p)
    return (2 / 3) * (trading + funding - fees)
