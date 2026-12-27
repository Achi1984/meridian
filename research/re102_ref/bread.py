def adjust(raw, breadth):
    if len(raw) != len(breadth):
        raise ValueError("raw and breadth must have equal lengths")

    result = []
    previous = 1
    for quota, market_breadth in zip(raw, breadth):
        if market_breadth is not None and market_breadth < 0.5:
            quota = max(0.25, quota - 0.25)
        previous = min(quota, previous + 0.25)
        result.append(previous)
    return result
