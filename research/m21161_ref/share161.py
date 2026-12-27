"""Offline contribution rule for daily core and satellite returns."""

from collections.abc import Sequence
from decimal import Decimal
from fractions import Fraction
from numbers import Real


def factor(core, sat):
    """Return the satellite factor using exact values, including for floats."""
    if any(
        not isinstance(values, Sequence) or isinstance(values, (str, bytes, bytearray))
        for values in (core, sat)
    ):
        raise ValueError("contributions must be sequences")
    if len(core) != len(sat) or len(core) > 20:
        raise ValueError("contributions must have equal length of at most 20")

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
    if len(core) < 20:
        return 1

    total = [a + b for a, b in zip(core, sat)]
    mean_total = sum(total) / 20
    deviations = [value - mean_total for value in total]
    variance = sum(value * value for value in deviations)
    covariance = sum(value * deviation for value, deviation in zip(sat, deviations))
    return 0.5 if variance > 0 and 5 * covariance > 2 * variance else 1
