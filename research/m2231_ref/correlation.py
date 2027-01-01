import math
from fractions import Fraction
from numbers import Real


def _values(series):
    if not isinstance(series, list):
        raise ValueError("returns must be lists")
    values = []
    for value in series:
        if isinstance(value, bool) or not isinstance(value, Real):
            raise ValueError("returns must be finite numbers")
        try:
            value = Fraction(value)
        except (OverflowError, TypeError, ValueError):
            raise ValueError("returns must be finite numbers") from None
        values.append(value)
    return values


def _deviations(values):
    shifted = [value - values[0] for value in values]
    largest = max(map(abs, shifted))
    if largest == 0:
        return None
    scaled = [float(value / largest) for value in shifted]
    mean = math.fsum(scaled) / len(scaled)
    deviations = [value - mean for value in scaled]
    scale = max(map(abs, deviations))
    if scale == 0:
        return None
    return [value / scale for value in deviations]


def corr(a, b):
    """Return Pearson correlation for paired finite daily returns."""
    a = _values(a)
    b = _values(b)
    if len(a) != len(b):
        raise ValueError("return lists must have equal length")
    if len(a) < 2:
        return None
    da = _deviations(a)
    db = _deviations(b)
    if da is None or db is None:
        return None
    numerator = math.fsum(x * y for x, y in zip(da, db))
    denominator = math.sqrt(math.fsum(x * x for x in da)) * math.sqrt(
        math.fsum(y * y for y in db)
    )
    return max(-1.0, min(1.0, numerator / denominator))
