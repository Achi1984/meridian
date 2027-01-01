"""PT04: synthetic matched-entry control; no feed, order, model or bot interface.

Fixed policies: 4h horizon; 1R initial stop; take 50% at 1R, the runner at
3R. Compare an entry-price runner stop vs a cost-aware runner stop. A
sampled bid/ask is a trigger and an execution proxy, never a guaranteed
fill. Entry is already executed, exit prices include an adverse 2bp
slippage proxy, fees are 8bp per side on executed notional. Funding events
are signed cash cost per unit, processed before a quote at the same time.
Use only synthetic fixtures, never historical or prospective data.
"""
from dataclasses import dataclass
from math import fsum, isfinite

from closed_candle_confluence import BAR_MS, CUTOFF_MS, SYMBOLS

HORIZON_MS = 16 * BAR_MS
FEE_RATE = 0.0008
EXIT_SLIP = 0.0002
TP1_FRACTION = 0.5
MAX_GAP_MS = BAR_MS


@dataclass(frozen=True)
class Entry:
    instrument: str
    time_ms: int
    side: str
    price: float  # already executed
    qty: float
    risk_distance: float


@dataclass(frozen=True)
class Quote:
    time_ms: int
    bid: float
    ask: float


@dataclass(frozen=True)
class Funding:
    time_ms: int
    cost_per_unit: float  # positive = debit, negative = credit


@dataclass(frozen=True)
class Fill:
    time_ms: int
    reason: str
    qty: float
    trigger_quote: float
    execution_price: float
    gross: float
    entry_fee: float
    exit_fee: float
    funding: float
    net: float


@dataclass(frozen=True)
class Result:
    fills: tuple
    gross: float
    fees: float
    funding: float
    net: float


@dataclass(frozen=True)
class Comparison:
    entry: Entry
    raw_entry: Result
    cost_aware: Result
    net_difference: float
    execution_authorized: bool = False


def _number(x):
    return type(x) in (float, int) and abs(x) <= 1e15 and isfinite(x)


def _positive(x):
    return _number(x) and 1e-12 <= x


def _direction(side):
    if side not in ("LONG", "SHORT"):
        raise ValueError("invalid side")
    return 1 if side == "LONG" else -1


def break_even_quote(entry_price, side, funding_per_unit):
    """Quote level for zero NET on a remaining unit (not the whole trade).

    Covers its pro-rata entry fee, known funding, exit fee and adverse
    exit slippage. Future funding, gaps and unfilled quotes are not covered.
    """
    s = _direction(side)
    if not _positive(entry_price) or not _number(funding_per_unit):
        raise ValueError("invalid break-even inputs")
    if s == 1:
        price = (entry_price * (1 + FEE_RATE) + funding_per_unit) / (1 - FEE_RATE)
    else:
        price = (entry_price * (1 - FEE_RATE) - funding_per_unit) / (1 + FEE_RATE)
    quote = price / (1 - s * EXIT_SLIP)
    if not _positive(quote):
        raise ValueError("no valid positive break-even quote")
    return quote


def _validate(entry, quotes, funding, data_kind):
    if data_kind != "synthetic" or not isinstance(entry, Entry):
        raise ValueError("synthetic matched-entry fixtures only")
    if (type(entry.time_ms) is not int or entry.time_ms < 0
            or entry.time_ms + HORIZON_MS >= CUTOFF_MS
            or not isinstance(entry.instrument, str)
            or entry.instrument not in {f"{x}-USDT-SWAP" for x in SYMBOLS}):
        raise ValueError("entry outside permitted fixture window or invalid instrument")
    s = _direction(entry.side)
    if not all(_positive(x) for x in (entry.price, entry.qty, entry.risk_distance)):
        raise ValueError("invalid entry")
    stop, t1, t2 = (entry.price - s * entry.risk_distance,
                    entry.price + s * entry.risk_distance,
                    entry.price + 3 * s * entry.risk_distance)
    if (min(stop, t1, t2) <= 0 or not s * (entry.price - stop) > 0
            or not s * (t1 - entry.price) > 0 or not s * (t2 - t1) > 0):
        raise ValueError("invalid or numerically degenerate stop or target")
    end = entry.time_ms + HORIZON_MS
    t = entry.time_ms
    for q in quotes:
        if (not isinstance(q, Quote) or type(q.time_ms) is not int
                or not t < q.time_ms <= min(end, t + MAX_GAP_MS)
                or not _positive(q.bid) or not _positive(q.ask) or q.ask < q.bid):
            raise ValueError("invalid, missing, or out-of-order quote")
        t = q.time_ms
    if t != end:
        raise ValueError("missing final horizon quote")
    t = entry.time_ms
    for f in funding:
        if (not isinstance(f, Funding) or type(f.time_ms) is not int
                or not t < f.time_ms <= end or not _number(f.cost_per_unit)):
            raise ValueError("invalid or out-of-order funding")
        t = f.time_ms


def _replay(entry, quotes, funding, cost_aware):
    s = _direction(entry.side)
    remaining = entry.qty
    partial = False
    stop = entry.price - s * entry.risk_distance
    t1 = entry.price + s * entry.risk_distance
    t2 = entry.price + 3 * s * entry.risk_distance
    end = entry.time_ms + HORIZON_MS
    funding_per_unit = 0.0
    fund_idx = 0
    fills = []

    for q in quotes:
        # Funding at or before this quote is already known; no future costs.
        while fund_idx < len(funding) and funding[fund_idx].time_ms <= q.time_ms:
            funding_per_unit += funding[fund_idx].cost_per_unit
            fund_idx += 1
        if not isfinite(funding_per_unit):
            raise ValueError("invalid accumulated funding")
        px = q.bid if s == 1 else q.ask
        if partial and cost_aware:
            level = break_even_quote(entry.price, entry.side, funding_per_unit)
            stop = max(stop, level) if s == 1 else min(stop, level)

        # One decision per sampled quote. Stop first, then terminal horizon.
        # A partial TP1 fill creates the runner stop for later quotes only.
        if s * (px - stop) <= 0:
            reason, qty = ("runner_stop" if partial else "initial_stop"), remaining
        elif q.time_ms == end:
            reason, qty = "horizon", remaining
        elif not partial and s * (px - t1) >= 0:
            reason, qty = "tp1", entry.qty * TP1_FRACTION
        elif partial and s * (px - t2) >= 0:
            reason, qty = "tp2", remaining
        else:
            continue

        execution_price = px * (1 - s * EXIT_SLIP)
        gross = s * qty * (execution_price - entry.price)
        entry_fee = qty * entry.price * FEE_RATE
        exit_fee = qty * execution_price * FEE_RATE
        funding_paid = qty * funding_per_unit
        net = gross - entry_fee - exit_fee - funding_paid
        if not all(isfinite(x) for x in (gross, entry_fee, exit_fee, funding_paid, net)):
            raise ValueError("invalid cash flow")
        fills.append(Fill(q.time_ms, reason, qty, px, execution_price, gross,
                          entry_fee, exit_fee, funding_paid, net))
        remaining -= qty
        if reason == "tp1":
            partial = True
            stop = entry.price
            if cost_aware:
                level = break_even_quote(entry.price, entry.side, funding_per_unit)
                stop = max(stop, level) if s == 1 else min(stop, level)
        else:
            break

    if remaining != 0:
        raise ValueError("incomplete exit path")
    return Result(tuple(fills), fsum(f.gross for f in fills),
                  fsum(f.entry_fee + f.exit_fee for f in fills),
                  fsum(f.funding for f in fills), fsum(f.net for f in fills))


def compare(entry, quotes, funding, *, data_kind):
    """Replay both arms on exactly the same validated synthetic evidence."""
    try:
        rows, events = tuple(quotes), tuple(funding)
    except TypeError as exc:
        raise ValueError("quote and funding sequences required") from exc
    _validate(entry, rows, events, data_kind)
    raw = _replay(entry, rows, events, False)
    aware = _replay(entry, rows, events, True)
    return Comparison(entry, raw, aware, aware.net - raw.net)
