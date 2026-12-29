"""Deterministic execution arithmetic for explicitly synthetic order books."""

from dataclasses import dataclass
from decimal import Decimal, DecimalException, InvalidOperation
from typing import Mapping, Sequence


class InvalidEvidence(ValueError):
    """Raised when supplied evidence is malformed or temporally ambiguous."""


class Unscorable(ValueError):
    """Raised when valid evidence cannot support a complete execution estimate."""


@dataclass(frozen=True)
class OrderBook:
    timestamp: int
    bids: tuple[tuple[Decimal, Decimal], ...]
    asks: tuple[tuple[Decimal, Decimal], ...]


@dataclass(frozen=True)
class Fill:
    quantity: Decimal
    notional: Decimal
    average_price: Decimal


@dataclass(frozen=True)
class RoundTrip:
    side: str
    quantity: Decimal
    entry: Fill
    exit: Fill
    entry_book_at: int
    exit_book_at: int
    gross_pnl: Decimal
    entry_fee: Decimal
    exit_fee: Decimal
    funding_pnl: Decimal
    net_pnl: Decimal


def _timestamp(value: object, label: str) -> int:
    if type(value) is not int or value < 0:
        raise InvalidEvidence(f"{label} must be a non-negative integer timestamp")
    return value


def _decimal(value: object, label: str, *, positive: bool = False) -> Decimal:
    if isinstance(value, bool) or not isinstance(value, (Decimal, int, str)):
        raise InvalidEvidence(f"{label} must be a decimal-compatible value")
    try:
        result = Decimal(value) if isinstance(value, (Decimal, int)) else Decimal(value)
    except (InvalidOperation, ValueError):
        raise InvalidEvidence(f"{label} must be a finite decimal") from None
    if not result.is_finite() or (positive and result <= 0):
        raise InvalidEvidence(f"{label} must be finite" + (" and positive" if positive else ""))
    return result


def _levels(value: object, label: str, *, descending: bool) -> tuple[tuple[Decimal, Decimal], ...]:
    if not isinstance(value, (list, tuple)):
        raise InvalidEvidence(f"{label} must be a list of [price, quantity] levels")
    parsed = []
    for index, level in enumerate(value):
        if not isinstance(level, (list, tuple)) or len(level) != 2:
            raise InvalidEvidence(f"{label}[{index}] must contain price and quantity")
        price = _decimal(level[0], f"{label}[{index}].price", positive=True)
        quantity = _decimal(level[1], f"{label}[{index}].quantity", positive=True)
        if parsed and (price >= parsed[-1][0] if descending else price <= parsed[-1][0]):
            order = "strictly descending" if descending else "strictly ascending"
            raise InvalidEvidence(f"{label} prices must be {order}")
        parsed.append((price, quantity))
    return tuple(parsed)


def _book(value: object) -> OrderBook:
    if not isinstance(value, Mapping) or set(value) != {"timestamp", "bids", "asks"}:
        raise InvalidEvidence("each book must contain only timestamp, bids, and asks")
    timestamp = _timestamp(value["timestamp"], "book timestamp")
    bids = _levels(value["bids"], "bids", descending=True)
    asks = _levels(value["asks"], "asks", descending=False)
    if bids and asks and bids[0][0] >= asks[0][0]:
        raise InvalidEvidence("best bid must be below best ask")
    return OrderBook(timestamp, bids, asks)


def select_first_complete_book(
    final_input_at: int,
    signal_at: int,
    received_at: int,
    books: Sequence[Mapping[str, object]],
) -> OrderBook:
    """Select the first two-sided book strictly after a received order."""
    final_input_at = _timestamp(final_input_at, "final input timestamp")
    signal_at = _timestamp(signal_at, "signal timestamp")
    received_at = _timestamp(received_at, "received timestamp")
    if not final_input_at < signal_at < received_at:
        raise InvalidEvidence("required order is final input < signal < received")
    if not isinstance(books, (list, tuple)):
        raise InvalidEvidence("books must be an ordered list")

    parsed = []
    previous_timestamp = None
    for raw_book in books:
        book = _book(raw_book)
        if previous_timestamp is not None and book.timestamp <= previous_timestamp:
            raise InvalidEvidence("book timestamps must be strictly increasing")
        parsed.append(book)
        previous_timestamp = book.timestamp

    for book in parsed:
        if book.timestamp > received_at and book.bids and book.asks:
            return book
    raise Unscorable("no complete order book strictly after receipt")


def _fill(book: OrderBook, action: str, quantity: Decimal) -> Fill:
    levels = book.asks if action == "buy" else book.bids
    remaining = quantity
    notional = Decimal(0)
    try:
        for price, available in levels:
            taken = min(remaining, available)
            level_notional = taken * price
            if level_notional <= 0 or level_notional.is_subnormal():
                raise Unscorable("decimal arithmetic underflowed during fill calculation")
            notional += level_notional
            remaining -= taken
            if remaining == 0:
                break
        if remaining:
            raise Unscorable(f"insufficient {action} depth for requested quantity")
        average_price = notional / quantity
        if (
            notional <= 0
            or average_price <= 0
            or notional.is_subnormal()
            or average_price.is_subnormal()
        ):
            raise Unscorable("decimal arithmetic underflowed during fill calculation")
        return Fill(quantity, notional, average_price)
    except DecimalException:
        raise Unscorable("decimal arithmetic exceeded the supported range") from None


def evaluate_round_trip(
    *,
    final_input_at: int,
    signal_at: int,
    entry_received_at: int,
    entry_books: Sequence[Mapping[str, object]],
    exit_received_at: int,
    exit_books: Sequence[Mapping[str, object]],
    side: str,
    quantity: object,
    fee_rate: object,
    funding_rate: object,
) -> RoundTrip:
    """Estimate a fully depth-supported round trip from synthetic books only.

    Positive funding rates are paid by longs and received by shorts. One
    funding settlement is applied to entry notional; each of the two fills
    incurs one fee.
    """
    if side not in ("long", "short"):
        raise InvalidEvidence("side must be 'long' or 'short'")
    quantity_value = _decimal(quantity, "quantity", positive=True)
    fee_rate_value = _decimal(fee_rate, "fee rate")
    funding_rate_value = _decimal(funding_rate, "funding rate")
    if fee_rate_value < 0:
        raise InvalidEvidence("fee rate must be non-negative")
    exit_received_at = _timestamp(exit_received_at, "exit received timestamp")

    entry_book = select_first_complete_book(
        final_input_at, signal_at, entry_received_at, entry_books
    )
    if exit_received_at <= entry_book.timestamp:
        raise InvalidEvidence("exit receipt must follow the selected entry book")
    exit_book = select_first_complete_book(
        final_input_at, signal_at, exit_received_at, exit_books
    )

    entry_action = "buy" if side == "long" else "sell"
    exit_action = "sell" if side == "long" else "buy"
    entry = _fill(entry_book, entry_action, quantity_value)
    exit_fill = _fill(exit_book, exit_action, quantity_value)
    direction = Decimal(1) if side == "long" else Decimal(-1)
    try:
        gross_pnl = direction * (exit_fill.notional - entry.notional)
        entry_fee = entry.notional * fee_rate_value
        exit_fee = exit_fill.notional * fee_rate_value
        funding_pnl = -direction * entry.notional * funding_rate_value
        net_pnl = gross_pnl - entry_fee - exit_fee + funding_pnl
    except DecimalException:
        raise Unscorable("decimal arithmetic exceeded the supported range") from None
    if fee_rate_value and (
        entry_fee <= 0
        or exit_fee <= 0
        or entry_fee.is_subnormal()
        or exit_fee.is_subnormal()
    ):
        raise Unscorable("decimal arithmetic underflowed during fee calculation")
    if funding_rate_value and (funding_pnl == 0 or funding_pnl.is_subnormal()):
        raise Unscorable("decimal arithmetic underflowed during funding calculation")
    return RoundTrip(
        side=side,
        quantity=quantity_value,
        entry=entry,
        exit=exit_fill,
        entry_book_at=entry_book.timestamp,
        exit_book_at=exit_book.timestamp,
        gross_pnl=gross_pnl,
        entry_fee=entry_fee,
        exit_fee=exit_fee,
        funding_pnl=funding_pnl,
        net_pnl=net_pnl,
    )
