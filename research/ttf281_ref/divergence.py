"""BTC price and volume divergence for 14 completed daily observations."""


def divergence(closes, volumes):
    """Return whether price rose over seven days while weekly volume fell.

    Both sequences must contain exactly 14 completed daily observations in
    chronological order.
    """
    if len(closes) != 14 or len(volumes) != 14:
        raise ValueError("closes and volumes must each contain 14 daily values")

    return closes[-1] > closes[-8] and sum(volumes[-7:]) < sum(volumes[:7])
