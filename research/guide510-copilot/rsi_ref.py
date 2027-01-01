import math


def rsi(closes):
    if len(closes) != 15 or any(not math.isfinite(close) or close <= 0 for close in closes):
        raise ValueError("expected 15 finite positive closing prices")

    changes = [current - previous for previous, current in zip(closes, closes[1:])]
    scale = max(abs(change) for change in changes)
    if scale == 0:
        return 50.0
    gains = sum(max(change, 0) / scale for change in changes)
    total = sum(abs(change) / scale for change in changes)
    return 100 * gains / total
