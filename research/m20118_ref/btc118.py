"""BTC defensive weight from 200 chronologically ordered daily closes."""

from collections.abc import Mapping, Set
from decimal import Decimal
from fractions import Fraction
from itertools import islice
from numbers import Real


def weight(closes):
    """Return the weight; caller supplies consecutive completed closes through yesterday."""
    if isinstance(closes, (Mapping, Set)):
        raise ValueError("closes must be chronologically ordered")
    try:
        values = list(islice(iter(closes), 201))
    except TypeError as exc:
        raise ValueError("closes must be an iterable of 200 prices") from exc
    if len(values) != 200:
        raise ValueError("exactly 200 closes are required")

    prices = []
    for value in values:
        if isinstance(value, bool) or not isinstance(value, (Real, Decimal)):
            raise ValueError("each close must be a positive finite number")
        try:
            price = Fraction(value)
        except (ValueError, OverflowError, TypeError) as exc:
            raise ValueError("each close must be a positive finite number") from exc
        if price <= 0:
            raise ValueError("each close must be a positive finite number")
        prices.append(price)

    return 0.5 if 200 * prices[-1] < sum(prices) else 1.0
