"""Independent offline reference for the EV block test and research ranking."""

from collections.abc import Sequence
from fractions import Fraction
from itertools import product
from numbers import Number


def _values(values, length=None):
    if not isinstance(values, Sequence) or isinstance(values, (str, bytes)):
        raise ValueError("values must be a sequence")
    if length is not None and len(values) != length:
        raise ValueError(f"expected {length} values")
    result = []
    for value in values:
        if isinstance(value, bool) or not isinstance(value, Number):
            raise ValueError("values must be finite numbers")
        try:
            result.append(Fraction(value))
        except (TypeError, ValueError, OverflowError) as exc:
            raise ValueError("values must be finite real numbers") from exc
    return result


def adjusted(weekly):
    """Return the one-sided sign-flip p-value, Bonferroni-adjusted for 60 tests.

    The seven non-overlapping three-week sums are independently sign-flipped.
    All 128 signed sums at least as large as the observed sum, within an
    absolute 1e-10 tolerance, count toward the p-value.
    """
    values = _values(weekly, 21)
    blocks = [sum(values[i:i + 3]) for i in range(0, 21, 3)]
    observed = sum(blocks)
    threshold = observed - Fraction(1, 10**10)
    extreme = sum(
        sum(sign * block for sign, block in zip(signs, blocks)) >= threshold
        for signs in product((-1, 1), repeat=7)
    )
    return min(1.0, extreme * 60 / 128)


def ranking(rows):
    """Rank IDs by strictly positive stress years, worst year, and then ID."""
    if not isinstance(rows, dict):
        raise ValueError("rows must be a dictionary")
    parsed = {}
    years = None
    for identifier, values in rows.items():
        values = _values(values)
        if len(values) not in (2, 3) or (years is not None and len(values) != years):
            raise ValueError("all rows must have the same two or three years")
        years = len(values)
        parsed[identifier] = values
    try:
        return sorted(
            parsed,
            key=lambda identifier: (
                -sum(value > 0 for value in parsed[identifier]),
                -min(parsed[identifier]),
                identifier,
            ),
        )
    except TypeError as exc:
        raise ValueError("IDs must be mutually sortable") from exc
