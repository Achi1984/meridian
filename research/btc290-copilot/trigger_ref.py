from statistics import median


def trigger(hour_open, bar_open, low, close, volume, prior96):
    return (
        low <= 0.98 * hour_open
        and close > bar_open
        and close >= 1.005 * low
        and volume >= 1.5 * median(prior96)
    )
