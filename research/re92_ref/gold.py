def weights(q):
    """Return the two equity, gold and cash weights for an RE85 quote."""
    if isinstance(q, bool) or q not in (0.25, 0.5, 0.75, 1):
        raise ValueError("q must be one of 0.25, 0.5, 0.75, or 1")
    return [q / 3, q / 3, 1 / 3, 2 * (1 - q) / 3]
