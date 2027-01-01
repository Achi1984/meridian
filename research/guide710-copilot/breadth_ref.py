def confirm(asset, btc, peers):
    """Confirm breadth from decimal seven-day returns."""
    return (
        btc < -0.02
        and asset < btc
        and sum(peer < 0 for peer in peers) * 2 > len(peers)
    )
