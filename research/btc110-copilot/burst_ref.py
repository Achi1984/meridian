"""Reference count of distinct seconds in a rolling 60-second window."""


def peak(seconds):
    """Return the maximum distinct seconds in any half-open 60-second window."""
    ordered = sorted(set(seconds))
    left = 0
    maximum = 0
    for right, second in enumerate(ordered):
        while second - ordered[left] >= 60:
            left += 1
        maximum = max(maximum, right - left + 1)
    return maximum
