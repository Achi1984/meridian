"""BTC spot/perpetual paired paper account. No private endpoints or order calls."""
from collections import deque
from decimal import Decimal
from statistics import median
import math

HOUR = 3_600_000
PERIOD = 8 * HOUR
FUNDING_WINDOW = 21
ENTRY = .00008
SPOT_COST = .0013  # fee 10 bp and slippage 3 bp
PERP_COST = .0008  # fee 5 bp and slippage 3 bp
CAPITAL = 1000.


# OKX instrument metadata frozen before the first cohort decision.
OKX_BTC_STEP = Decimal("0.0001")


def check_okx_sizes(read):
    for kind, symbol, fields in (
        ("SPOT", "BTC-USDT", {"baseCcy":"BTC", "quoteCcy":"USDT", "lotSz":"0.00000001", "minSz":"0.00001"}),
        ("SWAP", "BTC-USDT-SWAP", {"ctType":"linear", "settleCcy":"USDT", "ctValCcy":"BTC",
                                   "ctVal":"0.01", "ctMult":"1", "lotSz":"0.01", "minSz":"0.01"}),
    ):
        rows = read("public/instruments", instType=kind, instId=symbol)
        if len(rows) != 1 or rows[0]["instId"] != symbol or rows[0]["state"] != "live":
            raise ValueError("unavailable OKX instrument " + symbol)
        for key, expected in fields.items():
            actual = rows[0][key]
            if key in ("ctVal", "ctMult", "minSz", "lotSz"):
                matches = Decimal(actual) == Decimal(expected)
            else:
                matches = actual == expected
            if not matches:
                raise ValueError("OKX instrument specification changed: " + symbol + " " + key)


def entry_size(equity, price, step):
    budget = Decimal(str(equity)) * Decimal("0.4")
    price = Decimal(str(price))
    if budget <= 0:
        return 0.
    if step is None:
        return float(budget / price)
    return float((budget // (price * step)) * step)


def replay(events, start, mode="filtered", stress=1., warmup=(), step=None, archive_at=None):
    """Event = settlement ms, realized rate, mark at settlement, spot/perp opens one hour later."""
    equity = peak = CAPITAL
    drawdown = qty = funding = costs = basis = 0.
    if mode not in ("filtered", "always") or stress <= 0 or not all(map(math.isfinite, warmup)):
        raise ValueError("invalid model settings")
    rates = deque(warmup, maxlen=FUNDING_WINDOW)
    entered = exited = held = decisions = 0
    previous = None
    first_spot = None
    for t, rate, mark, spot, perp in events:
        if (not all(map(math.isfinite, (rate,mark,spot,perp))) or min(mark,spot,perp)<=0
                or t % PERIOD or (previous and t != previous[0]+PERIOD)):
            raise ValueError("invalid or missing eight-hour market observation")
        rates.append(rate)
        if t >= start:
            if first_spot is None and t != start:
                raise ValueError("missing first evaluation")
            if len(rates) != FUNDING_WINDOW:
                raise ValueError("missing funding warm-up")
            if first_spot is None:
                first_spot = spot
            decisions += 1
            if qty:
                change = qty*((spot-previous[1])-(perp-previous[2]))
                receipt = qty*mark*rate
                equity += change+receipt
                basis += change
                funding += receipt
                held += 1
            mean = sum(rates)/len(rates)
            active = mode=="always" or (mean>0 if qty else mean>=ENTRY)
            if archive_at is not None and t > archive_at and not qty:
                active = False
            if active != bool(qty):
                size = qty or entry_size(equity, max(spot,perp), step)
                charge = size*(spot*SPOT_COST+perp*PERP_COST)*stress
                equity -= charge
                costs += charge
                if qty:
                    exited += 1
                    qty = 0.
                elif size:
                    entered += 1
                    qty = size
            # All reported results reserve liquidation costs on any open legs.
            exit_cost = qty*(spot*SPOT_COST+perp*PERP_COST)*stress
            net = equity-exit_cost
            peak = max(peak,net)
            drawdown = max(drawdown,1-net/peak)
        previous = (t,spot,perp)
    if first_spot is None:
        raise ValueError("no evaluation events")
    return dict(equity=net,pnl=net-CAPITAL,funding=funding,basis=basis,costs=costs,
                exitReserve=exit_cost, drawdown=drawdown,entries=entered,exits=exited,
                quantity=qty,settlementsHeld=held,observations=decisions,meanRate=mean,
                cashBenchmark=CAPITAL,holdBenchmark=CAPITAL*(spot/first_spot)*(1-SPOT_COST*stress)/(1+SPOT_COST*stress),
                decisionAt=t+HOUR)


START = 1795968000000  # 2026-11-29 16:00 UTC
END = START + 30 * 24 * HOUR


def history(read, endpoint, symbol, first, last, funding=False):
    cursor = last + 1
    values = {}
    while cursor > first:
        params = {} if funding else {"bar": "1H"}
        rows = read(endpoint, instId=symbol, after=cursor, limit=100, **params)
        if not rows:
            break
        times = []
        for row in rows:
            stamp = int(row["fundingTime"] if funding else row[0])
            times.append(stamp)
            if first <= stamp <= last and (funding or row[-1] == "1"):
                value = float(row["realizedRate"] if funding else row[1])
                if stamp in values and values[stamp] != value:
                    raise ValueError("conflicting observations")
                values[stamp] = value
        oldest = min(times)
        if oldest >= cursor:
            raise ValueError("stalled pagination")
        cursor = oldest
    return values


def funding_diagnostics(rates, last):
    """Describe the frozen signal window using realized rates (decimal fractions)."""
    start = last - (FUNDING_WINDOW - 1) * PERIOD
    stamps = range(start, last + 1, PERIOD)
    window = [rates.get(t) for t in stamps]
    if any(value is None or not math.isfinite(value) for value in window):
        raise ValueError("incomplete or non-finite funding diagnostic window")
    positive = [value for value in window if value > 0]
    trimmed = sorted(window)[:-1]
    return {
        "firstSettlement": start,
        "lastSettlement": last,
        "count": len(window),
        "meanRate": sum(window) / len(window),
        "medianRate": median(window),
        "positiveCount": len(positive),
        "positiveShare": len(positive) / len(window),
        "largestPositiveShareOfPositiveRates": max(positive) / sum(positive) if positive else None,
        "meanRateExcludingHighest": sum(trimmed) / len(trimmed),
    }


def forward(now, read, archive_at=None):
    check_okx_sizes(read)
    last = min(END, ((now - 2 * HOUR) // PERIOD) * PERIOD)
    first = min(START, last) - (FUNDING_WINDOW - 1) * PERIOD
    swap = "BTC-USDT-SWAP"
    rates = history(read, "public/funding-rate-history", swap, first, last, True)
    if set(rates) != set(range(first, last + 1, PERIOD)):
        raise ValueError("unexpected funding schedule or missing rate")
    price_start = min(START, last)
    marks = history(read, "market/history-mark-price-candles", swap, price_start, last)
    spot = history(read, "market/history-candles", "BTC-USDT", price_start + HOUR, last + HOUR)
    perp = history(read, "market/history-candles", swap, price_start + HOUR, last + HOUR)
    events = [(t, rates[t], marks[t], spot[t+HOUR], perp[t+HOUR])
              for t in range(price_start, last + 1, PERIOD)]
    accounts = {}
    for mode in ("always", "filtered"):
        if last < START:
            accounts[mode] = dict(equity=CAPITAL, pnl=0, quantity=0, settlementsHeld=0)
        else:
            warmup = [rates[t] for t in range(first, START, PERIOD)]
            accounts[mode] = replay(events, START, mode, warmup=warmup, step=OKX_BTC_STEP, archive_at=archive_at)
    phase = "planned" if last < START else "final" if last == END else "running"
    diagnostics = funding_diagnostics(rates, last) if last >= START else None
    return dict(fundingDiagnostics=diagnostics, asOf=now, start=START, lastObservation=last, btcLot=float(OKX_BTC_STEP), phase=phase, accounts=accounts)


if __name__ == "__main__":
    import json
    import time
    from okx_rejection_paper import read
    from pathlib import Path
    from btc_paper_archive import cutoff_from_snapshot
    cutoff = cutoff_from_snapshot(json.loads(Path("previous.json").read_text()), "lastObservation", PERIOD)
    result = forward(int(time.time()*1000), read, cutoff)
    result["archiveAt"] = cutoff
    if result["phase"] != "final":
        result["phase"] = "manage_only" if any(a["quantity"] for a in result["accounts"].values()) else "archived"
    print(json.dumps(result, allow_nan=False))
