"""Independent first-book VWAP reference for synthetic SA06 cases."""

from decimal import Decimal, InvalidOperation
from math import isfinite


WINDOW_MS = 60_000


def _positive(value):
    if isinstance(value, bool):
        raise ValueError("invalid number")
    try:
        number = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        raise ValueError("invalid number") from None
    if not number.is_finite() or number <= 0:
        raise ValueError("invalid number")
    if not isfinite(float(number)):
        raise ValueError("invalid number")
    return number


def _as_float(value):
    result = float(value)
    if not isfinite(result):
        raise ValueError("invalid result")
    return result


def _levels(book, key):
    levels = book[key]
    if not isinstance(levels, (list, tuple)) or not levels:
        raise ValueError("empty depth")

    parsed = []
    for level in levels:
        if not isinstance(level, (list, tuple)) or len(level) != 2:
            raise ValueError("invalid level")
        price, size = (_positive(value) for value in level)
        if parsed and (price <= parsed[-1][0] if key == "asks" else price >= parsed[-1][0]):
            raise ValueError("unordered levels")
        parsed.append((price, size))
    return parsed


def first_book_vwap(books, *, received_at_ms, side, quantity):
    """Quote a full-size market order against the first book in a 60s window.

    ``received_at_ms`` is the inclusive start of the observation window.
    The earliest book received by ``received_at_ms + 60000`` is final: an
    invalid or insufficient first book is never replaced by a later snapshot.
    """
    if type(received_at_ms) is not int or received_at_ms < 0:
        raise ValueError("invalid receipt time")
    if side not in ("buy", "sell"):
        raise ValueError("invalid side")
    wanted = _positive(quantity)
    if not isinstance(books, (list, tuple)):
        raise ValueError("invalid books")

    deadline = received_at_ms + WINDOW_MS
    first = None
    for book in books:
        if not isinstance(book, dict) or type(book.get("received_ms")) is not int:
            return {"status": "invalid_book"}
        stamp = book["received_ms"]
        if received_at_ms <= stamp <= deadline and (first is None or stamp < first["received_ms"]):
            first = book

    if first is None:
        return {"status": "no_book"}

    try:
        asks = _levels(first, "asks")
        bids = _levels(first, "bids")
        if bids[0][0] >= asks[0][0]:
            raise ValueError("crossed book")
        levels = asks if side == "buy" else bids

        remaining = wanted
        notional = Decimal(0)
        for price, available in levels:
            filled = min(remaining, available)
            notional += price * filled
            remaining -= filled
            if remaining == 0:
                break
        if remaining:
            return {
                "status": "insufficient_depth",
                "available_quantity": _as_float(wanted - remaining),
                "requested_quantity": _as_float(wanted),
            }

        return {
            "status": "quoted",
            "received_ms": first["received_ms"],
            "side": side,
            "quantity": _as_float(wanted),
            "notional": _as_float(notional),
            "vwap": _as_float(notional / wanted),
        }
    except (KeyError, TypeError, ValueError, ArithmeticError):
        return {"status": "invalid_book"}
