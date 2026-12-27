"""Reference signal for 31 chronological, completed one-minute candles."""

import math


def signal(high, low, close, volume, btc):
    """Return breakout direction, using BTC closes 15 minutes apart."""
    series = (high, low, close, volume, btc)
    if any(len(values) != 31 for values in series):
        return 0
    if not all(math.isfinite(value) for values in series for value in values):
        return 0

    average_volume = sum(volume[:-1]) / 30
    if average_volume <= 0 or volume[-1] < 2.5 * average_volume:
        return 0

    if close[-1] > max(high[-16:-1]) and btc[-1] >= btc[-16]:
        return 1
    if close[-1] < min(low[-16:-1]) and btc[-1] <= btc[-16]:
        return -1
    return 0
