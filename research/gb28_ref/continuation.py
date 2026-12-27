def continuation(low, high, close, volume, buy):
    return (
        high > low
        and low <= close <= low + 0.25 * (high - low)
        and volume > 0
        and buy < volume / 2
    )
