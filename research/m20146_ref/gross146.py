"""Decompose per-entry net results into gross results and costs."""

from decimal import Decimal
from fractions import Fraction
from numbers import Real


def decompose(rows):
    """Return gross, fees, funding, net and mean net as exact Fractions.

    Gross is net plus fees and funding. Fees are nonnegative; positive
    funding is a cost and negative funding a credit. Floats retain their
    exact binary value. Invalid or empty input raises ValueError.
    """
    gross = fees_total = funding_total = net_total = Fraction(0)
    count = 0
    try:
        iterator = iter(rows)
    except TypeError as exc:
        raise ValueError("rows must be a nonempty iterable") from exc

    for row in iterator:
        try:
            net, fees, funding = row
        except (TypeError, ValueError) as exc:
            raise ValueError("each entry must have three values") from exc
        values = (net, fees, funding)
        if any(isinstance(value, bool) or not isinstance(value, (Real, Decimal))
               for value in values):
            raise ValueError("entry values must be finite numbers")
        try:
            net, fees, funding = map(Fraction, values)
        except (TypeError, ValueError, OverflowError) as exc:
            raise ValueError("entry values must be finite numbers") from exc
        if fees < 0:
            raise ValueError("fees must be nonnegative")
        gross += net + fees + funding
        fees_total += fees
        funding_total += funding
        net_total += net
        count += 1

    if not count:
        raise ValueError("rows must be nonempty")
    return gross, fees_total, funding_total, net_total, net_total / count
