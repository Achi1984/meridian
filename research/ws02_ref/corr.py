"""Offline reference correlations for aligned daily return sequences."""

from itertools import combinations
from math import isfinite
from statistics import correlation


def pairs(curves):
    """Return Pearson correlations for each name pair over its latest 60 returns.

    Sequences are ordered oldest to newest and must have equally sized trailing
    windows of at least two finite values. A constant window yields None.
    """
    result = {}
    for a, b in combinations(sorted(curves), 2):
        x, y = curves[a][-60:], curves[b][-60:]
        if len(x) != len(y) or len(x) < 2:
            raise ValueError("paired return windows must have equal length of at least two")
        if not all(isfinite(value) for value in (*x, *y)):
            raise ValueError("returns must be finite")
        if all(value == x[0] for value in x) or all(value == y[0] for value in y):
            result[a, b] = None
        else:
            result[a, b] = correlation(x, y)
    return result
