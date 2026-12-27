from itertools import combinations
from math import isfinite
from statistics import correlation, mean


def average(data):
    """Return the mean pairwise Pearson correlation of three return series."""
    if len(data) != 3:
        raise ValueError("expected three return series")
    length = len(data[0])
    if length < 2 or any(len(series) != length for series in data):
        raise ValueError("return series must have the same length of at least two")
    if any(not isfinite(value) for series in data for value in series):
        raise ValueError("return series must contain only finite values")
    if any(all(value == series[0] for value in series) for series in data):
        raise ValueError("return series must not be constant")
    return mean(correlation(left, right) for left, right in combinations(data, 2))
