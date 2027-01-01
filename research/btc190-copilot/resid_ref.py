"""Independent, offline reference for the BTC-beta residual."""

from fractions import Fraction
from math import isfinite


def residual(alt, btc, alt_hour, btc_hour):
    """Evaluate the hourly residual using only the supplied historical returns."""
    if not isinstance(alt, list) or not isinstance(btc, list):
        raise ValueError("historical returns must be lists")
    if len(alt) != len(btc) or len(alt) < 2:
        raise ValueError("historical returns must have equal length of at least two")

    values = alt + btc + [alt_hour, btc_hour]
    try:
        if any(type(value) not in (int, float) or not isfinite(value) for value in values):
            raise ValueError("returns must be finite numbers")
    except OverflowError as exc:
        raise ValueError("returns must be finite numbers") from exc

    x = [Fraction(value) for value in btc]
    y = [Fraction(value) for value in alt]
    n = len(x)
    sum_x = sum(x)
    variance = n * sum(value * value for value in x) - sum_x * sum_x
    if not variance:
        raise ValueError("BTC returns must have nonzero variance")
    covariance = n * sum(a * b for a, b in zip(x, y)) - sum_x * sum(y)
    result = Fraction(alt_hour) - covariance / variance * Fraction(btc_hour)
    try:
        return float(result)
    except OverflowError as exc:
        raise ValueError("residual is not representable as a float") from exc
