"""Offline reference for active short trade net PnL in USDT."""


def net(entry, exit_price, size, funding, multiplier):
    """Return USDT PnL; signed funding per coin is added, multiplier applies to costs."""
    quantity = size / entry
    return quantity * (entry - exit_price + funding) - (
        size + quantity * exit_price
    ) * 0.0011 * multiplier
