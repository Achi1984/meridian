from fractions import Fraction


def winner(asset_open, asset_next, btc_open, btc_next):
    """Return whether the asset rose and outperformed BTC over the week."""
    try:
        prices = tuple(Fraction(price) for price in
                       (asset_open, asset_next, btc_open, btc_next))
    except (ValueError, OverflowError) as exc:
        raise ValueError("prices must be positive and finite") from exc
    if any(price <= 0 for price in prices):
        raise ValueError("prices must be positive and finite")

    asset_open, asset_next, btc_open, btc_next = prices
    return asset_next > asset_open and asset_next * btc_open > btc_next * asset_open
