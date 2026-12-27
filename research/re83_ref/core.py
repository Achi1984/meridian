def weights(active):
    """Return ETF weights in signal order, leaving inactive satellites as cash."""
    signals = tuple(active)
    if len(signals) != 3:
        raise ValueError("expected three signals")
    if any(type(signal) is not bool for signal in signals):
        raise TypeError("signals must be bool")
    return [(0.6 + 0.4 * signal) / 3 for signal in signals]
