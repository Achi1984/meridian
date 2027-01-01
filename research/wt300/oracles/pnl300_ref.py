from math import fsum, isfinite


def net(p, q, d, carry, bp):
    """Return account-fraction PnL for a fixed-quantity position.

    Positive funding rates charge longs; carry must cover events after entry
    through and including exit.
    """
    if not isfinite(p) or not isfinite(q) or p <= 0 or q <= 0:
        raise ValueError("entry and exit prices must be finite and positive")
    if d not in (-1, 1):
        raise ValueError("direction must be -1 or 1")
    if not isfinite(bp) or bp < 0:
        raise ValueError("basis-point costs must be finite and non-negative")

    funding_terms = []
    for price, rate in carry:
        if not isfinite(price) or price <= 0 or not isfinite(rate):
            raise ValueError("carry prices must be finite and positive, and rates finite")
        funding_terms.append(-d * rate * price / p)

    funding = fsum(funding_terms)
    trading = d * (q - p) / p
    fees = bp / 10_000 * (1 + q / p)
    return (2 / 3) * (trading + funding - fees)

