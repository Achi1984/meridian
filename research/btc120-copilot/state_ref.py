def classify(side, level, prices):
    """Classify a nonempty chronological path for side 1 or -1."""
    state = "held"
    for price in prices:
        if side * (price - level) <= 0:
            state = "inside"
        elif state == "inside":
            state = "reclaimed"
    return state
