def fill(side, prior, opening, high, low):
    if side not in (-1, 1):
        raise ValueError("side must be -1 or 1")

    limit = prior * (1 - side * 0.0002)
    if side == 1 and opening > limit and low < limit:
        return limit
    if side == -1 and opening < limit and high > limit:
        return limit
    return None
