def decide(previous, target, weights):
    """Decide whether the ETF allocation requires rebalancing."""
    return (
        previous is None
        or previous != target
        or any(abs(weight - target / 3) >= 0.05 - 1e-12 for weight in weights)
    )
