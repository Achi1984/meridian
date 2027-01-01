"""Isolated best-quote order flow imbalance reference."""

from math import isfinite


def _validate(book):
    if not isinstance(book, tuple) or len(book) != 4:
        raise ValueError("book must be a four-value tuple")
    try:
        if any(isinstance(value, bool) or not isfinite(value) or value <= 0
               for value in book) or book[0] >= book[2]:
            raise ValueError("invalid book")
    except (TypeError, OverflowError):
        raise ValueError("invalid book") from None
    return book


def change(old, new):
    """Return the Cont best-bid/ask order flow contribution."""
    bid, bid_size, ask, ask_size = _validate(old)
    new_bid, new_bid_size, new_ask, new_ask_size = _validate(new)
    return (float(new_bid_size) * (new_bid >= bid)
            - float(bid_size) * (new_bid <= bid)
            - float(new_ask_size) * (new_ask <= ask)
            + float(ask_size) * (new_ask >= ask))
