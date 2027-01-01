"""Combine the two independently funded RE91 account series."""

import math
from decimal import Decimal
from fractions import Fraction
from numbers import Rational, Real


def combine(a, b):
    """Return pointwise total equity for two accounts starting at 500 USD."""
    if not isinstance(a, list) or not isinstance(b, list):
        raise ValueError("account series must be lists")
    if not a or len(a) != len(b):
        raise ValueError("account series must be nonempty and equally long")
    for series in (a, b):
        for balance in series:
            if (
                isinstance(balance, bool)
                or not isinstance(balance, (Real, Decimal))
                or (
                    not isinstance(balance, Rational)
                    and not (
                        balance.is_finite()
                        if isinstance(balance, Decimal)
                        else math.isfinite(balance)
                    )
                )
                or balance <= 0
            ):
                raise ValueError("account balances must be positive finite numbers")
        if series[0] != 500:
            raise ValueError("each account must start at 500 USD")
    totals = []
    for left, right in zip(a, b):
        try:
            totals.append(left + right)
        except TypeError:
            totals.append(Fraction(left) + Fraction(right))
    return totals
