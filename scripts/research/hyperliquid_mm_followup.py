"""Public trade-through evidence for three-minute flat-inventory shadow quotes.

The gated and symmetric comparisons use the same published quote levels and
the same trade tape. Crossing a price does not establish a maker fill.
"""
from decimal import Decimal, InvalidOperation

LIFETIME_MS = 180_000
MAX_BOOK_AGE_MS = 5_000


def price(value):
    try:
        result = Decimal(str(value))
    except InvalidOperation:
        return None
    return result if result.is_finite() and result > 0 else None


def fresh_mid(book, coin, now):
    if not isinstance(book, dict) or book.get("coin") != coin:
        return None
    at = book.get("time")
    if type(at) is not int or not 0 <= now - at <= MAX_BOOK_AGE_MS:
        return None
    try:
        bids, asks = book["levels"]
        bid, ask = price(bids[0]["px"]), price(asks[0]["px"])
    except (ValueError, KeyError, TypeError, IndexError):
        return None
    if bid is None or ask is None or bid >= ask:
        return None
    return at, (bid + ask) / 2


def followup(previous, trades, book, now, *, continuous=False):
    """Use confirmed polling continuity plus boundary prints for full coverage."""
    start = previous.get("publishedAt")
    if type(start) is not int or previous.get("status") != "observed":
        return {"status": "unavailable", "reason": "missing_published_observation"}
    end = start + LIFETIME_MS
    coin = previous["coin"]
    flat = next((row for row in previous["scenarios"] if row["q"] == 0), None)
    if flat is None:
        return {"status": "unavailable", "reason": "missing_flat_quote"}
    tape = {}
    valid = isinstance(trades, list)
    for trade in trades if valid else []:
        if not isinstance(trade, dict) or trade.get("coin") != coin:
            valid = False
            continue
        at, tid, side = trade.get("time"), trade.get("tid"), trade.get("side")
        px, size = price(trade.get("px")), price(trade.get("sz"))
        if (type(at) is not int or at > now or type(tid) is not int or
                side not in ("A", "B") or px is None or size is None):
            valid = False
            continue
        observation = (at, side, px, size)
        if tid in tape and tape[tid] != observation:
            valid = False
            tape[tid] = None  # Conflicting prints cannot prove a crossing.
        else:
            tape[tid] = observation
    prints = sorted((data[0], tid, *data[1:]) for tid, data in tape.items() if data)
    covered = bool(valid and continuous and prints and prints[0][0] <= start and
                   prints[-1][0] >= end and now >= end)
    during = [item for item in prints if start < item[0] < end]
    midpoint = fresh_mid(book, coin, now)

    def test_side(side, level):
        quote = price(level)
        if quote is None:
            return dict(status="unavailable")
        contra = price(previous.get("ask" if side == "bid" else "bid"))
        if contra is None or (quote >= contra if side == "bid" else quote <= contra):
            return dict(status="not_passive")
        for at, tid, aggressor, px, size in during:
            through = (aggressor == "A" and px < quote if side == "bid" else
                       aggressor == "B" and px > quote)
            if through:
                evidence = dict(status="through_observed", quotePx=str(quote), observedAt=at,
                                observedTradeId=tid, tradePx=str(px), tradeSizeBase=str(size))
                if midpoint and midpoint[0] > at:
                    move = (midpoint[1] / quote - 1) * (10_000 if side == "bid" else -10_000)
                    evidence.update(midAt=midpoint[0], midPx=str(midpoint[1]),
                                    signedMidVsQuoteBps=round(float(move), 6))
                return evidence
        return dict(status="no_through_observed" if covered else "unknown", quotePx=str(quote))

    symmetric = {side: test_side(side, flat["model" + side.title()]) for side in ("bid", "ask")}
    gated = {}
    for side in ("bid", "ask"):
        if previous.get("gate") not in ("bid", "ask", "none"):
            gated[side] = dict(status="unknown")
        elif previous["gate"] == side:
            gated[side] = dict(status="withdrawn")
        else:
            gated[side] = test_side(side, flat.get(side))
    return dict(status="evaluated" if now >= end else "pending", coin=coin,
                publishedAt=start, expiresAt=end, checkedAt=now, continuous=bool(continuous),
                coverage="bracketed" if covered else "unknown",
                earliestTapeAt=prints[0][0] if prints else None,
                latestTapeAt=prints[-1][0] if prints else None, inWindowPrints=len(during),
                symmetric=symmetric, gated=gated)
