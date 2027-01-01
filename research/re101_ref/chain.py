from collections.abc import Sequence
from math import isfinite


def _validate(series, name):
    if not isinstance(series, Sequence) or isinstance(series, (str, bytes)) or not series:
        raise ValueError(f"{name} must be a non-empty course series")

    previous_day = None
    for index, course in enumerate(series):
        if not isinstance(course, (tuple, list)) or len(course) != 2:
            raise ValueError(f"{name} courses must be (day, price) pairs")

        day, price = course
        try:
            valid_price = isfinite(price) and price > 0
            increasing_day = index == 0 or day > previous_day
        except (OverflowError, TypeError, ValueError):
            raise ValueError(f"{name} courses must have ordered days and positive finite prices") from None
        if not valid_price:
            raise ValueError(f"{name} prices must be positive and finite")
        if not increasing_day:
            raise ValueError(f"{name} days must be strictly increasing")
        previous_day = day


def extend(old, new):
    """Append new daily returns to old, whose final day overlaps new's first day."""
    _validate(old, "old")
    _validate(new, "new")
    if old[-1][0] != new[0][0]:
        raise ValueError("old and new must share the ending/starting day")

    extended = list(old)
    chained_price = old[-1][1]
    previous_new_price = new[0][1]
    for day, new_price in new[1:]:
        try:
            chained_price = chained_price * (new_price / previous_new_price)
            valid_chained_price = isfinite(chained_price) and chained_price > 0
        except (OverflowError, TypeError, ValueError):
            raise ValueError("chained prices must remain positive and finite") from None
        if not valid_chained_price:
            raise ValueError("chained prices must remain positive and finite")
        extended.append((day, chained_price))
        previous_new_price = new_price
    return extended
