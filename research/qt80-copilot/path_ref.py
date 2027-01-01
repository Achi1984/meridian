def metrics(returns):
    """Return final wealth and maximum peak-to-trough drawdown."""
    wealth = 1.0
    peak = 1.0
    max_drawdown = 0.0
    for value in returns:
        wealth *= 1.0 + value
        peak = max(peak, wealth)
        max_drawdown = max(max_drawdown, (peak - wealth) / peak)
    return wealth, max_drawdown
