"""Referenzimplementierung der Halteentscheidung (rein synthetisch)."""
import math


def _valid(x):
    return (
        isinstance(x, (int, float))
        and not isinstance(x, bool)
        and math.isfinite(x)
        and x > 0
    )


def extend(entry, close_4h, close_3h):
    """True, wenn close_4h > entry und close_4h > close_3h.

    Ungültige Preise (nicht numerisch, bool, NaN, inf, <= 0) -> False.
    """
    if not (_valid(entry) and _valid(close_4h) and _valid(close_3h)):
        return False
    return close_4h > entry and close_4h > close_3h
