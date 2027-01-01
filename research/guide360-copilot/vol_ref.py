"""Reference volatility sizing for 49 consecutive closes."""

from math import isfinite
from statistics import pstdev


def size(closes):
    if len(closes) != 49 or any(not isfinite(close) or close <= 0 for close in closes):
        raise ValueError("expected 49 positive finite closes")

    returns = [current / previous - 1 for previous, current in zip(closes, closes[1:])]
    if any(not isfinite(value) for value in returns):
        raise ValueError("returns must be finite")
    sigma = pstdev(returns)
    return min(100, 0.5 / sigma) if sigma else 100
