def sweep(wallet, trend, annual):
    if isinstance(wallet, bool):
        raise TypeError("wallet must be a non-negative amount")
    if not wallet >= 0:
        raise ValueError("wallet must be non-negative")
    if type(trend) is not bool or type(annual) is not bool:
        raise TypeError("trend and annual must be booleans")

    transfer = wallet if trend else 0
    investment = 0 if annual else transfer
    return transfer, investment
