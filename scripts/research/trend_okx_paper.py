"""Slow BTC/ETH trend (#1504) as a pure paper ledger on public OKX X-Perp data. No key, no orders.

Rules: research/OKX-XPERP-V1-STEP2-PREREGISTRATION.md, part A and its paper amendment.
The ledger advances over complete 5-minute candles from a saved cursor. Every decision uses the
60 Binance spot days that closed before 00:00 UTC and executes at the 00:10 UTC candle open, so a
late or missed run changes nothing. Missing data stops the cursor; nothing is guessed or skipped.
Usage: trend_okx_paper.py STATE_IN|new STATE_OUT
"""
import json
import sys
import time
from datetime import datetime, timezone
from urllib.request import Request, urlopen

DAY, BAR, FUNDING = 86_400_000, 300_000, 28_800_000
BEGIN = 1_798_848_000_000                 # 2027-01-02 00:00 UTC, fixed before the first entry
CONTRACTS = {"BTC": "BTC-USD_UM_XPERP-310404", "ETH": "ETH-USD_UM_XPERP-310404"}
START, LEVERAGE, MAX_DRAWDOWN = 500., .5, .30
COSTS = {"basis": .0016, "stress": .0032}
OKX = "https://eea.okx.com/api/v5/"
MAX_PAGES = 12                            # at most 12.5 days per run


def fetch(url):
    with urlopen(Request(url, headers={"User-Agent": "Meridian-paper/1"}), timeout=20) as reply:
        return json.load(reply)


def okx(path):
    reply = fetch(OKX + path)
    if reply.get("code") != "0":
        raise ValueError("OKX " + str(reply.get("code")))
    return reply["data"]


def signal(closes):
    if len(closes) != 60:
        raise ValueError("signal needs 60 closed days")
    now, old, last = sum(closes[10:]) / 50, sum(closes[:50]) / 50, closes[-1]
    return 1 if last > now > old else -1 if last < now < old else 0


def read_signal(coin, day):
    """day: 00:00 UTC of the decision. Only candles that closed before it."""
    rows = fetch("https://data-api.binance.vision/api/v3/klines?symbol=" + coin
                 + f"USDT&interval=1d&startTime={day - 60 * DAY}&endTime={day - 1}&limit=60")
    if [int(r[0]) for r in rows] != [day - (60 - i) * DAY for i in range(60)]:
        raise ValueError(coin + ": daily candles incomplete")
    return signal([float(r[4]) for r in rows])


def read_bars(coin, cursor, now):
    """Complete, consecutive candles from the cursor on."""
    bars, t = {}, cursor
    for _ in range(MAX_PAGES):
        if t + BAR > now:
            break
        rows = okx(f"market/history-candles?instId={CONTRACTS[coin]}&bar=5m&limit=300&after={t + 300 * BAR}")
        page = {int(r[0]): tuple(map(float, r[1:5])) for r in rows if int(r[0]) >= t and r[-1] == "1"}
        before = t
        while t in page:
            o, h, l, c = page[t]
            if not 0 < l <= min(o, c) <= max(o, c) <= h:
                raise ValueError(coin + ": invalid candle")
            bars[t] = page[t]
            t += BAR
        if t < before + 300 * BAR:
            break
    return bars, t


def read_funding(coin, cursor):
    """Settled rates, and the time up to which they are complete."""
    rates, after = {}, ""
    for _ in range(5):
        rows = okx(f"public/funding-rate-history?instId={CONTRACTS[coin]}&limit=100{after}")
        rates.update({int(r["fundingTime"]): float(r["realizedRate"]) for r in rows})
        if not rows or min(rates) <= cursor - FUNDING:
            break
        after = f"&after={min(rates)}"
    times = sorted(rates)
    if not times or times[0] > cursor:
        raise ValueError(coin + ": funding incomplete")
    done = max(t for t in times if t <= cursor)
    for t in times[times.index(done) + 1:]:
        if t - done > FUNDING:
            break
        done = t
    return rates, done + FUNDING


def new_state():
    return {"id": "MERIDIAN-TREND-OKX-PAPER", "version": 1, "startMs": BEGIN, "cursor": BEGIN,
            "contracts": CONTRACTS, "signals": {}, "daily": [],
            "books": {name: {"costPerSide": cost, "peak": 2 * START, "maxDrawdown": 0., "halt": False,
                             "stoppedAt": None, "trades": [],
                             "coins": {c: {"cash": START, "qty": 0., "entry": 0., "before": START,
                                           "fees": 0., "funding": 0.} for c in CONTRACTS}}
                      for name, cost in COSTS.items()}}


def close(book, coin, price, t, reason):
    c = book["coins"][coin]
    fee = abs(c["qty"]) * price * book["costPerSide"]
    c["cash"] += c["qty"] * (price - c["entry"]) - fee
    c["fees"] += fee
    trade = next(x for x in reversed(book["trades"]) if x["coin"] == coin)
    trade.update(exitAt=t, exit=price, reason=reason, net=c["cash"] - c["before"])
    c.update(qty=0., entry=0.)


def enter(book, coin, side, price, t):
    c = book["coins"][coin]
    if c["cash"] <= 0:
        return
    c["before"] = c["cash"]
    c["qty"], c["entry"] = side * LEVERAGE * c["cash"] / price, price
    fee = abs(c["qty"]) * price * book["costPerSide"]
    c["cash"] -= fee
    c["fees"] += fee
    book["trades"].append({"coin": coin, "side": side, "entryAt": t, "entry": price})


def value(c, price):
    return c["cash"] + c["qty"] * (price - c["entry"])


def step(book, t, bars, rates, targets):
    """One candle for both coins. targets is set only on the 00:10 candle."""
    for coin, c in book["coins"].items():
        rate = rates[coin].get(t)
        if rate is not None and c["qty"]:
            charge = c["qty"] * bars[coin][0] * rate
            c["cash"] -= charge
            c["funding"] += charge
    if book["halt"] and not book["stoppedAt"]:
        for coin, c in book["coins"].items():
            if c["qty"]:
                close(book, coin, bars[coin][0], t, "Verlustgrenze")
        book["stoppedAt"] = t
    elif targets and not book["stoppedAt"]:
        for coin, c in book["coins"].items():
            side = (c["qty"] > 0) - (c["qty"] < 0)
            if side != targets[coin]:
                if side:
                    close(book, coin, bars[coin][0], t, "Signal")
                if targets[coin]:
                    enter(book, coin, targets[coin], bars[coin][0], t)
    high = low = 0.
    for coin, c in book["coins"].items():
        _, h, l, _ = bars[coin]
        high += value(c, h if c["qty"] >= 0 else l)
        low += value(c, l if c["qty"] >= 0 else h)
    book["peak"] = max(book["peak"], high)      # cautious: high before low of the same candle
    drop = 1 - low / book["peak"]
    book["maxDrawdown"] = max(book["maxDrawdown"], drop)
    if drop >= MAX_DRAWDOWN:
        book["halt"] = True                     # closed at the next candle open


def advance(state, bars, rates, until, get_signal=read_signal):
    t = state["cursor"]
    while t < until:
        targets = None
        # A halted book needs no signal. If only one is halted, a failed signal read keeps the shared
        # cursor; the next run books that stop at the same candle open.
        if t % DAY == 2 * BAR and not all(b["halt"] for b in state["books"].values()):
            day = t // DAY * DAY
            key = datetime.fromtimestamp(day / 1000, timezone.utc).strftime("%Y-%m-%d")
            if key not in state["signals"]:
                state["signals"][key] = {c: get_signal(c, day) for c in CONTRACTS}
            targets = state["signals"][key]
        now = {c: bars[c][t] for c in CONTRACTS}
        for book in state["books"].values():
            step(book, t, now, rates, targets)
        t += BAR
        state["cursor"] = t
        state["marks"] = {c: now[c][3] for c in CONTRACTS}
        if t % DAY == 0:
            state["daily"].append({"date": datetime.fromtimestamp((t - DAY) / 1000, timezone.utc).strftime("%Y-%m-%d"),
                                   **{n: equity(b, state["marks"]) for n, b in state["books"].items()}})


def equity(book, marks):
    """Value if everything were closed now, exit costs included."""
    return sum(value(c, marks[k]) - abs(c["qty"]) * marks[k] * book["costPerSide"]
               for k, c in book["coins"].items())


def run(state, now):
    error = None
    if now >= state["cursor"] + BAR:
        try:
            bars, rates, ends = {}, {}, []
            for coin in CONTRACTS:
                bars[coin], end = read_bars(coin, state["cursor"], now)
                rates[coin], ready = read_funding(coin, state["cursor"])
                ends += [end, ready]
            advance(state, bars, rates, min(ends))
        except (OSError, ValueError, KeyError, IndexError, TypeError) as problem:
            error = f"{type(problem).__name__}: {problem}"
    lag = now - state["cursor"]
    state.update(asOf=now, error=error, stale=lag > FUNDING)
    marks = state.get("marks")
    state["summary"] = {n: {"equity": equity(b, marks) if marks else 2 * START,
                            "net": equity(b, marks) - 2 * START if marks else 0.,
                            "maxDrawdownPct": 100 * b["maxDrawdown"],
                            "closed": sum("exitAt" in x for x in b["trades"]),
                            "open": {k: c["qty"] for k, c in b["coins"].items() if c["qty"]},
                            "stoppedAt": b["stoppedAt"]} for n, b in state["books"].items()}
    return state


def main(source, out):
    now = int(time.time() * 1000)
    if source == "new":
        if now >= BEGIN + DAY:      # a missing ledger is then a loss, not a first start
            sys.exit("ledger missing after the start day: restore it from the paper-dashboard-data history")
        state = new_state()
    else:
        with open(source) as f:
            state = json.load(f)
        if (state.get("id"), state.get("version"), state.get("startMs"), state.get("contracts")) != (
                "MERIDIAN-TREND-OKX-PAPER", 1, BEGIN, CONTRACTS):
            sys.exit("unknown state file")
    run(state, now)
    with open(out, "w") as f:
        json.dump(state, f, indent=1, sort_keys=True)
    print(json.dumps({k: state[k] for k in ("cursor", "error", "stale", "summary")}, indent=1, ensure_ascii=False))
    print(json.dumps(dict(list(state["signals"].items())[-1:])))
    if state["error"] or state["stale"]:
        sys.exit(1)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
