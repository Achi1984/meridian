"""M15.23/24. Schedule discretionary short exits independently of stops."""
from decimal import Decimal


def planned(opens, entry, kind):
    """Return next open after first signal, capped by the 120-hour expiry.

    Use decimal cross-products to include exact threshold prices. The caller
    resolves earlier stops, gaps at execution, funding and transaction costs.
    """
    if kind not in ('hold', 'target', 'squeeze', 'trail', 'combo'):
        raise ValueError('unknown exit rule')
    if len(opens) != 120:
        raise ValueError('expected 120 hourly opens')
    if kind == 'hold':
        return 120
    start = Decimal(str(entry))
    low = start
    for h, price in enumerate(opens):
        px = Decimal(str(price))
        low = min(low, px)
        if kind in ('squeeze', 'combo') and h >= 3:
            if 20 * px >= 21 * Decimal(str(opens[h - 3])):
                return h + 1
        if kind == 'target' and 10 * px <= 9 * start:
            return h + 1
        if kind in ('trail', 'combo') and 10 * low <= 9 * start:
            if 20 * (px - low) >= start:
                return h + 1
    return 120
