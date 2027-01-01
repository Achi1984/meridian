def phase(opens, side):
    """Compare the last daily open with its 200-day mean and 20-day direction."""
    last = opens[-1]
    return last > sum(opens) / 200, side * (last / opens[-21] - 1) > 0
