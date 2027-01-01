"""Independent buy-volume share for fifteen completed minutes."""

import math


def buy_share(rows):
    """Return the volume-weighted taker buy share of exactly 15 minutes."""
    if not isinstance(rows, list) or len(rows) != 15:
        raise ValueError("expected a list of 15 volume pairs")

    for row in rows:
        if not isinstance(row, (tuple, list)) or len(row) != 2:
            raise ValueError("expected pairs of volume and taker buy volume")
        volume, buy = row
        if (type(volume) is not float or type(buy) is not float
                or not math.isfinite(volume) or not math.isfinite(buy)
                or volume < 0 or buy < 0 or buy > volume):
            raise ValueError("invalid volume or taker buy volume")

    scale = max(volume for volume, _ in rows)
    if scale == 0:
        raise ValueError("total volume must be positive")
    total = math.fsum(volume / scale for volume, _ in rows)
    buys = math.fsum(buy / scale for _, buy in rows)
    return buys / total
