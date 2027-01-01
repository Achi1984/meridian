def detect(prices, first, last):
    """Return strict 20-day breakout indices and directions."""
    events = []
    i = first
    while i <= last:
        previous = prices[i - 20:i]
        if prices[i] > max(previous):
            events.append((i, 1))
            i += 4
        elif prices[i] < min(previous):
            events.append((i, -1))
            i += 4
        else:
            i += 1
    return events
