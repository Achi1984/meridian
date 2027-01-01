def cascade(events):
    """Return the sole qualifying side in one bar, or zero.

    A side qualifies when three distinct event seconds fit in a half-open
    60-second window. Events may be in any order.
    """
    seconds = {1: set(), -1: set()}
    for timestamp, side in events:
        seconds[side].add(timestamp)

    qualified = {}
    for side, timestamps in seconds.items():
        ordered = sorted(timestamps)
        qualified[side] = any(
            ordered[i + 2] - ordered[i] < 60
            for i in range(len(ordered) - 2)
        )
    return int(qualified[1]) - int(qualified[-1])
