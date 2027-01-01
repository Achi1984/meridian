def targets(q, breadth, short, long):
    return max(0.25, q - 0.25), max(0.25, breadth - 0.25 * (short > long))
