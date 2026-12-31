"""Offline synthetic quote-and-size reference, not a backtest or execution evidence.

Rules fixed before the accompanying tests:
* All timestamps are nonnegative integer UTC epoch milliseconds. A signal is
  actionable only once received; its source time cannot follow receipt. The
  caller supplies a decision time, which cannot precede signal receipt.
* A quote must have both source and receipt times strictly after signal receipt,
  source no later than receipt, and receipt no later than the decision. This
  deliberately excludes even late-arriving pre-signal market observations.
* At decision time, select the first received eligible update (source time
  breaks equal-receipt ties). Only that update may be used: an invalid, stale,
  or insufficient update is not replaced with an older one. Decision and
  receipt must be within max_wait_ms of signal receipt, inclusive; quote age
  is decision minus source time and must be at most max_age_ms, inclusive.
  Future-received quotes cannot influence the decision.
* A linear USDT contract represents ctVal * ctMult base units. ctMult defaults
  to the explicitly assumed fixed 1; an explicit value must be positive. Floor
  either the requested base quantity or the USDT budget divided by execution
  price to whole lotSz contract increments, never upwards. The result must meet
  minSz and fit displayed ask contracts for a buy or bid contracts for a sell.
  Both prices and both displayed sizes must be finite and positive; bid must
  not exceed ask. No partial or imputed fills.
* The ALGO/WLD metadata below are invented fixtures, not authoritative OKX
  instrument specifications. This reference omits fees, latency beyond the
  supplied timestamps, queue position, and real-world execution effects.
"""

from dataclasses import dataclass
from decimal import Decimal, localcontext


@dataclass(frozen=True)
class Signal:
    source_ms: int
    received_ms: int


@dataclass(frozen=True)
class Quote:
    source_ms: int
    received_ms: int
    bid: Decimal
    ask: Decimal
    bid_contracts: Decimal
    ask_contracts: Decimal


@dataclass(frozen=True)
class Instrument:
    name: str
    ct_val: Decimal
    lot_sz: Decimal
    min_sz: Decimal
    ct_mult: Decimal = Decimal("1")


# Deliberately fabricated values for tests; never use as live instrument data.
SYNTHETIC_INSTRUMENTS = {
    "ALGO-USDT-SWAP": Instrument("ALGO-USDT-SWAP", Decimal("10"), Decimal("1"), Decimal("2")),
    "WLD-USDT-SWAP": Instrument("WLD-USDT-SWAP", Decimal("0.1"), Decimal("0.5"), Decimal("1")),
}


@dataclass(frozen=True)
class Result:
    reason: str
    contracts: Decimal | None = None
    price: Decimal | None = None
    quote_source_ms: int | None = None
    quote_received_ms: int | None = None


def _time(value):
    if type(value) is not int or value < 0:
        raise ValueError("timestamps and durations must be nonnegative integer milliseconds")


def _positive(value):
    return isinstance(value, Decimal) and value.is_finite() and value > 0


def _floor_contracts(quantity, factors, lot_sz):
    # Integer ratios avoid a Decimal context rounding a quotient up at a boundary.
    numerator, denominator = quantity.as_integer_ratio()
    for factor in (*factors, lot_sz):
        factor_num, factor_den = factor.as_integer_ratio()
        numerator *= factor_den
        denominator *= factor_num
    lots = numerator // denominator
    with localcontext() as ctx:
        ctx.prec = max(1, len(str(lots)) + len(lot_sz.as_tuple().digits))
        return Decimal(lots) * lot_sz


def decide(signal, quotes, decision_ms, max_wait_ms, max_age_ms,
           instrument, side, base_quantity=None, budget_usdt=None):
    """Evaluate one synthetic decision using only quotes received by decision_ms."""
    for value in (signal.source_ms, signal.received_ms, decision_ms, max_wait_ms, max_age_ms):
        _time(value)
    if signal.source_ms > signal.received_ms or signal.received_ms > decision_ms:
        raise ValueError("invalid signal chronology")
    if side not in ("buy", "sell"):
        raise ValueError("side must be buy or sell")
    if (base_quantity is None) == (budget_usdt is None):
        raise ValueError("specify exactly one of base quantity or USDT budget")
    quantity = base_quantity if base_quantity is not None else budget_usdt
    if not all(_positive(value) for value in
               (instrument.ct_val, instrument.ct_mult, instrument.lot_sz,
                instrument.min_sz, quantity)):
        raise ValueError("metadata and size must be finite positive Decimals")
    if decision_ms - signal.received_ms > max_wait_ms:
        return Result("wait_expired")

    eligible = []
    for quote in quotes:
        _time(quote.received_ms)
        if quote.received_ms > decision_ms:
            continue
        _time(quote.source_ms)
        if quote.source_ms > quote.received_ms:
            raise ValueError("quote source cannot follow receipt")
        if quote.source_ms > signal.received_ms and quote.received_ms > signal.received_ms:
            eligible.append(quote)
    if not eligible:
        return Result("no_quote")
    # An ambiguous simultaneous update must not depend on input ordering.
    first_key = min((q.received_ms, q.source_ms) for q in eligible)
    first = [q for q in eligible if (q.received_ms, q.source_ms) == first_key]
    if len(first) != 1:
        return Result("ambiguous_quote")
    quote = first[0]
    if decision_ms - quote.source_ms > max_age_ms:
        return Result("stale_quote")
    if not all(_positive(value) for value in
               (quote.bid, quote.ask, quote.bid_contracts, quote.ask_contracts)):
        return Result("invalid_quote")
    if quote.bid > quote.ask:
        return Result("invalid_quote")
    price = quote.ask if side == "buy" else quote.bid
    factors = (instrument.ct_val, instrument.ct_mult)
    if budget_usdt is not None:
        factors += (price,)
    contracts = _floor_contracts(quantity, factors, instrument.lot_sz)
    if contracts < instrument.min_sz:
        return Result("below_minimum")
    available = quote.ask_contracts if side == "buy" else quote.bid_contracts
    if contracts > available:
        return Result("insufficient_liquidity")
    return Result("synthetic_fill", contracts, price,
                  quote.source_ms, quote.received_ms)
