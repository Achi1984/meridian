"""Offline variance attribution for daily core and satellite contributions."""

from collections.abc import Sequence
from decimal import Decimal
from fractions import Fraction
from numbers import Real


def shares(core, sat):
    """Return exact Fraction shares; floating-point inputs retain their exact values."""
    if any(
        not isinstance(values, Sequence) or isinstance(values, (str, bytes))
        for values in (core, sat)
    ):
        raise ValueError("contributions must be sequences")
    if len(core) != len(sat) or len(core) < 2:
        raise ValueError("contributions must have equal length of at least two")

    def convert(values):
        result = []
        for value in values:
            if isinstance(value, bool) or not isinstance(value, (Real, Decimal)):
                raise ValueError("contributions must be finite numbers")
            try:
                result.append(Fraction(value))
            except (TypeError, ValueError, OverflowError) as exc:
                raise ValueError("contributions must be finite numbers") from exc
        return result

    core = convert(core)
    sat = convert(sat)
    total = [a + b for a, b in zip(core, sat)]
    mean_total = sum(total) / len(total)
    deviations = [value - mean_total for value in total]
    variance = sum(value * value for value in deviations)
    if not variance:
        raise ValueError("total variance must be nonzero")
    return (
        sum(value * deviation for value, deviation in zip(core, deviations)) / variance,
        sum(value * deviation for value, deviation in zip(sat, deviations)) / variance,
    )
