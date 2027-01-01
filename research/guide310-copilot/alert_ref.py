def first(start, end, side, events):
    """Return the earliest opposing-event alarm strictly inside the interval."""
    alarms = (
        (timestamp // 1800 + 1) * 1800
        for timestamp, direction in events
        if start < timestamp < end and direction == -side
    )
    return min((alarm for alarm in alarms if alarm < end), default=None)
