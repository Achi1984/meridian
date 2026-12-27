"""Equalize planned volatility across return paths without leverage."""

import math
from fractions import Fraction
from numbers import Number
from statistics import variance


def weights(paths):
    """Return weights targeting the smallest sample volatility.

    Weights too small for a float may round to zero.
    """
    if not isinstance(paths, list) or not paths:
        raise ValueError("paths must be a non-empty list")

    variances = []
    length = None
    for path in paths:
        if not isinstance(path, list) or len(path) < 2:
            raise ValueError("each path must be a list of at least two returns")
        if length is None:
            length = len(path)
        elif len(path) != length:
            raise ValueError("paths must have equal lengths")

        returns = []
        for value in path:
            if isinstance(value, bool) or not isinstance(value, Number):
                raise ValueError("returns must be finite numbers")
            try:
                returns.append(Fraction(value))
            except (TypeError, ValueError, OverflowError, ZeroDivisionError) as exc:
                raise ValueError("returns must be finite real numbers") from exc

        path_variance = variance(returns)
        if path_variance <= 0:
            raise ValueError("each path must have positive variance")
        variances.append(path_variance)

    target = min(variances)
    result = []
    for path_variance in variances:
        ratio = target / path_variance
        exponent = (ratio.numerator.bit_length() - ratio.denominator.bit_length()) // 2
        if exponent < -1075:
            result.append(0.0)
        else:
            scaled = ratio * Fraction(2) ** (-2 * exponent)
            result.append(math.ldexp(math.sqrt(float(scaled)), exponent))
    return result
