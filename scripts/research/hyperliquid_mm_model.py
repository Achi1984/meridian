"""Indicative Avellaneda–Stoikov levels in midpoint-relative bps; public observations only."""
from math import isfinite, log, log1p
from statistics import stdev

MINUTE = 60_000
RETURNS = 20
PRINTS = 20
GAMMA = 0.02
KAPPA = 0.057
HORIZON_MIN = 3
CAP = 4


def positive(value):
    value = float(value)
    if not isfinite(value) or value <= 0:
        raise ValueError("invalid_price_or_size")
    return value


def sigma_from_closes(coin, candles, now):
    end = now - now % MINUTE
    first = end - (RETURNS + 1) * MINUTE
    closes = {}
    for c in candles:
        start = c["t"]
        if not first <= start < end:
            continue
        if (c["s"] != coin or c["i"] != "1m" or start % MINUTE or
                c["T"] != start + MINUTE - 1 or start in closes):
            raise ValueError("invalid_candle_series")
        closes[start] = positive(c["c"])
    if len(closes) != RETURNS + 1:
        raise ValueError("missing_closed_minutes")
    ordered = [closes[start] for start in range(first, end, MINUTE)]
    return stdev(10_000 * (log(b) - log(a)) for a, b in zip(ordered, ordered[1:]))


def order_flow(coin, trades, now):
    recent = {}
    for trade in trades:
        at = trade["time"]
        if trade["coin"] != coin or type(at) is not int or at > now:
            raise ValueError("invalid_trade")
        if now - at > 2 * MINUTE:
            continue
        ident = trade["tid"]
        side = trade["side"]
        if type(ident) is not int or side not in ("A", "B"):
            raise ValueError("invalid_trade")
        record = (at, side, positive(trade["sz"]), positive(trade["px"]))
        if ident in recent and recent[ident] != record:
            raise ValueError("conflicting_trade")
        recent[ident] = record
    if len(recent) < PRINTS:
        raise ValueError("insufficient_fresh_trades")
    # Keep venue ordering for equal timestamps; the tid is a hash, not a sequence.
    # If only some of the boundary timestamp's trades would fit, their order is unknown.
    ordered = sorted(recent.values(), key=lambda row: row[0], reverse=True)
    if len(ordered) > PRINTS and ordered[PRINTS - 1][0] == ordered[PRINTS][0]:
        raise ValueError("ambiguous_trade_cutoff")
    window = ordered[:PRINTS]
    buy = sum(sz for _, side, sz, _ in window if side == "B")
    sell = sum(sz for _, side, sz, _ in window if side == "A")
    return dict(buyBase=buy, sellBase=sell, signedImbalance=(buy-sell)/(buy+sell),
                firstAt=window[-1][0], lastAt=window[0][0], count=len(window))


def flow_gate(signed, previous):
    if signed >= 0.70:
        return "ask"
    if signed <= -0.70:
        return "bid"
    if previous == "ask" and signed >= 0.60:
        return "ask"
    if previous == "bid" and signed <= -0.60:
        return "bid"
    if previous not in ("ask", "bid", "none") and abs(signed) >= 0.60:
        return "unknown"
    return "none"


def levels(mid, best_bid, best_ask, sigma, gate):
    variance = GAMMA * sigma ** 2 * HORIZON_MIN
    width = variance + 2 / GAMMA * log1p(GAMMA / KAPPA)
    scenarios = []
    for q in range(-CAP, CAP + 1):
        skew_bps = -q * variance
        reservation = mid * (1 + skew_bps / 10_000)
        bid = mid * (1 + (skew_bps - width / 2) / 10_000)
        ask = mid * (1 + (skew_bps + width / 2) / 10_000)
        scenarios.append(dict(q=q, reservation=reservation, reservationOffsetBps=skew_bps,
                              modelBid=bid, modelAsk=ask,
                              bid=bid if q < CAP and gate not in ("bid", "unknown") and 0 < bid < best_ask else None,
                              ask=ask if q > -CAP and gate not in ("ask", "unknown") and ask > best_bid else None))
    return width, scenarios


def observe(coin, book, trades, candles, now, previous_gate=None):
    """now is local receipt time in epoch ms. q is a hypothetical inventory in quote units."""
    result = dict(coin=coin, asOf=now, status="unavailable", gate="unknown", scenarios=[])
    try:
        if book["coin"] != coin or type(book["time"]) is not int or not 0 <= now-book["time"] <= 15_000:
            raise ValueError("stale_or_wrong_book")
        bids, asks = book["levels"]
        bid, ask = positive(bids[0]["px"]), positive(asks[0]["px"])
        positive(bids[0]["sz"])
        positive(asks[0]["sz"])
        if bid >= ask:
            raise ValueError("crossed_book")
        mid = bid / 2 + ask / 2
        result.update(bookAt=book["time"], bid=bid, ask=ask, mid=mid)
        sigma = sigma_from_closes(coin, candles, now)
        flow = order_flow(coin, trades, now)
        gate = flow_gate(flow["signedImbalance"], previous_gate)
        width, scenarios = levels(mid, bid, ask, sigma, gate)
        result.update(status="observed", gate=gate, sigmaBpsPerSqrtMinute=sigma,
                      spreadBps=width, flow=flow, scenarios=scenarios)
    except (ValueError, KeyError, TypeError, IndexError, OverflowError) as error:
        result["reason"] = str(error)
    return result
