"""Independent ALGO 120 entry reference; no market filter."""

from statistics import median


def entries(bars, first, last):
    """Return eligible signal indices in the inclusive interval."""
    if first < 97:
        raise ValueError('insufficient lookback')

    result = []
    i = first
    while i <= last:
        bar = bars[i - 1]
        if (bar['high'] >= 1.02 * bars[i - 4]['open']
                and bar['close'] < bar['open']
                and bar['close'] <= .995 * bar['high']
                and bar['volume'] >= 1.5 * median(
                    b['volume'] for b in bars[i - 97:i - 1])):
            result.append(i)
            i += 8
        else:
            i += 1
    return result
