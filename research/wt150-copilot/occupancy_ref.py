"""Count occupied bars in inclusive integer intervals."""


def occupied(intervals):
    """Return the size of the union; each interval must have start <= end."""
    ordered = sorted(intervals)
    if not ordered:
        return 0

    start, end = ordered[0]
    total = 0
    for next_start, next_end in ordered[1:]:
        if next_start <= end + 1:
            end = max(end, next_end)
        else:
            total += end - start + 1
            start, end = next_start, next_end
    return total + end - start + 1
