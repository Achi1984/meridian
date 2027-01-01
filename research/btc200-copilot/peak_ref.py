"""Independent count of distinct seconds in a rolling 60-second window."""


def peak(seconds: list[int]) -> int:
    ordered = sorted(set(seconds))
    left = 0
    result = 0
    for right, second in enumerate(ordered):
        while second - ordered[left] >= 60:
            left += 1
        result = max(result, right - left + 1)
    return result
