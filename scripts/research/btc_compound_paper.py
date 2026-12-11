"""Forward-only BTC perpetual paper cohort. All OKX requests are public."""
import json
import math
import time
from pathlib import Path

from okx_rejection_paper import read

HOUR = 3600000
SYMBOL = "BTC-USDT-SWAP"
FEE = 0.0005
SLIP = 0.0003
WARMUP = 112


def account():
    return dict(balance=1000., equity=1000., peak=1000., drawdown=0., closed=0)


def cohort(now):
    first = (now + HOUR - 1) // HOUR * HOUR
    return dict(instrument=SYMBOL, version=1, start=first, cursor=first, phase="running",
                bots={side: dict(position=None, compound=account(), fixed=account(), trades=[])
                      for side in ("Long", "Short")})


def series(first, end):
    bars = {}
    cursor = end
    while cursor > first:
        rows = read("market/history-candles", instId=SYMBOL, bar="1H", after=cursor, limit=100)
        if not rows:
            raise ValueError("missing BTC history")
        for ts,o,h,l,c,*rest in rows:
            t = int(ts)
            if first <= t < end and rest[-1] == "1":
                bar = tuple(map(float,(o,h,l,c)))
                if not all(map(math.isfinite,bar)) or not 0 < bar[2] <= min(bar[0],bar[3]) <= max(bar[0],bar[3]) <= bar[1]:
                    raise ValueError("invalid candle")
                bars[t] = bar
        oldest = min(int(r[0]) for r in rows)
        if oldest >= cursor:
            raise ValueError("nonadvancing candles")
        cursor = oldest
    if sorted(bars) != list(range(first,end,HOUR)):
        raise ValueError("incomplete hourly candles")
    return bars


def funding(first, end):
    rates = {}
    cursor = end
    while cursor > first:
        rows = read("public/funding-rate-history", instId=SYMBOL, after=cursor, limit=100)
        if not rows:
            raise ValueError("incomplete funding history")
        for row in rows:
            t = int(row["fundingTime"])
            rate = float(row["realizedRate"])
            if t % HOUR or not math.isfinite(rate):
                raise ValueError("unexpected funding observation")
            rates[t] = rate
        oldest = min(int(r["fundingTime"]) for r in rows)
        if oldest >= cursor:
            raise ValueError("nonadvancing funding history")
        cursor = oldest
    return rates


def funding_for_hour(t, rates, schedules):
    if t in rates:
        return rates[t], True
    # An announced settlement requires a receipt, including for a genuine zero.
    if any(end == t for _, end in schedules):
        raise ValueError("scheduled funding receipt missing")
    covered = any(observed <= t < end for observed, end in schedules)
    return 0., covered


def setup(history, t, sign):
    # Aggregate UTC-aligned, fully closed 4h candles. Compare adjacent 3-bar ranges.
    closed = t // (4*HOUR) * 4*HOUR
    legs = [[history[u+i*HOUR] for i in range(4)] for u in range(closed-24*HOUR,closed,4*HOUR)]
    def extremes(leg):
        return max(b[1] for group in leg for b in group), min(b[2] for group in leg for b in group)
    earlier, recent = extremes(legs[:3]), extremes(legs[3:])
    if any(sign*(b-a)<=0 for a,b in zip(earlier,recent)):
        return None, "4h-Trend fehlt"
    pull, confirm = history[t-2*HOUR], history[t-HOUR]
    if sign*(pull[3]-pull[0]) >= 0:
        return None, "Wartet auf Rücksetzer"
    if sign*(confirm[3]-pull[1 if sign==1 else 2]) <= 0:
        return None, "Bestätigung fehlt"
    stop = min(pull[2],confirm[2]) if sign==1 else max(pull[1],confirm[1])
    return stop, "Signal bestätigt"


def trail(history,t,sign):
    window = [history[u] for u in range(t-22*HOUR,t+HOUR,HOUR)]
    atr = sum(max(h-l,abs(h-prev[3]),abs(l-prev[3])) for prev,(_,h,l,_) in zip(window,window[1:])) / 22
    return (max(b[1] for b in window[1:])-3*atr if sign==1
            else min(b[2] for b in window[1:])+3*atr)


def step(bot, history, t, sign, rate, funding_known=True, observed_at=None, protect_gain=False, *, allow_entry=True):
    o,h,l,c = history[t]
    p = bot["position"]
    opened = None
    if p:
        reason = "Position gehalten"
        if not funding_known:
            p.setdefault("unverifiedFundingHours", []).append(t)
        p["fundingPerBTC"] -= sign*o*rate
    elif not allow_entry:
        reason = "Archiviert – keine neuen Einstiege"
    else:
        stop, reason = setup(history,t,sign)
        entry = o*(1+sign*SLIP)
        if stop is not None and sign*(o-stop)<=0:
            reason = "Eröffnung jenseits des Stops"
        elif stop is not None:
            stop_fill = stop*(1-sign*SLIP)
            unit = sign*(entry-stop_fill) + FEE*(entry+stop_fill)
            qty = {k:min((a["balance"]*.005 if k=="compound" else 5)/unit,
                         a["balance"]/entry) for k,a in ((k,bot[k]) for k in ("compound","fixed"))}
            reason = "Risikobudget erschöpft"
            if min(qty.values())>0:
                reason = "Position eröffnet"
                p = bot["position"] = dict(at=t,entry=entry,stop=stop,qty=qty,fundingPerBTC=0.,unverifiedFundingHours=[])
                if protect_gain:
                    p["initialDistance"] = sign*(entry-stop)
                if observed_at is not None:
                    p["entryObservedAt"] = observed_at
                opened = dict(p)  # Preserve original risk before the first trailing update.
    hit = p and (l<=p["stop"] if sign==1 else h>=p["stop"])
    if p:
        price = (min(o,p["stop"]) if sign==1 else max(o,p["stop"])) if hit else c
        fill = price*(1-sign*SLIP)
        per_btc = sign*(fill-p["entry"])-FEE*(fill+p["entry"])+p["fundingPerBTC"]
        for k,q in p["qty"].items():
            a = bot[k]
            a["equity"] = a["balance"]+q*per_btc
            a["peak"] = max(a["peak"],a["equity"])
            a["drawdown"] = max(a["drawdown"],1-a["equity"]/a["peak"])
            if hit:
                a["balance"] = a["equity"]
                a["closed"] += 1
        if hit:
            bot["trades"].append(dict(entryBar=p["at"],exitBar=t,entry=p["entry"],exit=fill,
                                      unverifiedFundingHours=p.get("unverifiedFundingHours"),
                                      fees={k:q*FEE*(fill+p["entry"]) for k,q in p["qty"].items()},
                                      funding={k:q*p["fundingPerBTC"] for k,q in p["qty"].items()},
                                      net={k:q*per_btc for k,q in p["qty"].items()}))
            trade = bot["trades"][-1]
            for field in ("entryObservedAt", "entryKnownBy"):
                if field in p:
                    trade[field] = p[field]
            if observed_at is not None:
                trade["exitObservedAt"] = observed_at
            reason = "Am Stop geschlossen"
            bot["position"] = None
        else:
            level = trail(history,t,sign)
            if protect_gain and sign*(c-p["entry"]) >= p["initialDistance"]:
                # Install after this close; next bar can gap through the stop.
                flat = p["entry"]*(1+sign*FEE)/((1-sign*FEE)*(1-sign*SLIP))
                level = max(level,flat) if sign==1 else min(level,flat)
            p["stop"] = max(p["stop"],level) if sign==1 else min(p["stop"],level)
    bot["decision"] = {"closeMs": t+HOUR, "reason": reason}

    return opened


def short_sizing_comparison(trades):
    """Compare realized PnL at both sizes on the same recorded fills."""
    def finite_pair(values):
        return isinstance(values, dict) and all(
            type(values.get(arm)) in (int, float) and math.isfinite(values[arm])
            for arm in ("compound", "fixed")
        )

    def summarize(pairs):
        compound = math.fsum(pair["compound"] for pair in pairs)
        fixed = math.fsum(pair["fixed"] for pair in pairs)
        winners = [pair for pair in pairs if pair["compound"] > 0]
        # Stable tie break uses the first recorded close at the highest PnL.
        best = max(winners, key=lambda pair: pair["compound"], default=None)
        return {
            "count": len(pairs),
            "compoundNetUSDT": compound if pairs else None,
            "fixedNetUSDT": fixed if pairs else None,
            "differenceUSDT": compound - fixed if pairs else None,
            "winningCompoundPairs": len(winners),
            "largestWinnerCompoundNetUSDT": best["compound"] if best else None,
            "compoundNetWithoutLargestWinnerUSDT": compound - best["compound"] if best else None,
            "fixedNetWithoutLargestWinnerUSDT": fixed - best["fixed"] if best else None,
        }

    paired, verified = [], []
    unverified = 0
    for trade in trades:
        coverage = trade.get("unverifiedFundingHours")
        funding_complete = coverage == [] and finite_pair(trade.get("funding"))
        if not funding_complete:
            unverified += 1
        net = trade.get("net")
        if finite_pair(net):
            paired.append(net)
            if funding_complete:
                verified.append(net)
    return {
        "allPairs": summarize(paired),
        "verifiedPairs": summarize(verified),
        "unpricedPairs": len(trades) - len(paired),
        "unverifiedFundingPairs": unverified,
    }


def new_short_exit_study(now):
    return {"version": 1, "start": ((now + HOUR - 1) // HOUR) * HOUR,
            "basis": "paired modeled exits at primary short compound quantity",
            "policy": {"riskMultipleAtClose": 1, "closeFractionAtNextOpen": 0.5,
                       "remainderStop": "cost-adjusted entry plus existing Chandelier"},
            "summary": {"completedPairs": 0, "fundingVerifiedPairs": 0,
                        "verifiedControlNet": 0., "verifiedChallengerNet": 0.,
                        "verifiedNetDifference": 0.},
            "active": None, "pairs": []}


def short_exit_leg(pair, quantity, raw_price, t, observed, reason):
    fill = raw_price * (1 + SLIP)
    entry = pair["entry"]
    fees = quantity * FEE * (entry + fill)
    funding_amount = quantity * pair["fundingPerBTC"]
    net = quantity * (entry - fill) - fees + funding_amount
    pair["legs"].append({"bar": t, "observedAt": observed, "reason": reason,
                         "qty": quantity, "fill": fill, "fees": fees, "funding": funding_amount,
                         "net": net, "fundingComplete": not pair["unverifiedFundingHours"]})
    pair["remainingQty"] -= quantity


def measure_giveback(pair, t, control_net, funding_complete):
    metrics = pair.get("hourlyGiveback")
    if metrics is None:
        return
    metrics["fundingVerified"] = funding_complete
    challenger_net = pair["challengerRealizedNet"] + pair["challengerOpenNet"]
    for name, net in (("control", control_net), ("challenger", challenger_net)):
        arm = metrics.setdefault(name, {"peakProfitUSDT": 0., "peakBar": None})
        if net > arm["peakProfitUSDT"]:
            arm.update(peakProfitUSDT=net, peakBar=t)
        arm.update(netUSDT=net, profitGivenBackUSDT=arm["peakProfitUSDT"]-max(0., net))


def compare_short_exit(study, bot, opened, history, t, rate, known, observed):
    """Shadow each new primary short at the same size, including same-bar stops."""
    if t < study["start"]:
        return
    pair = study["active"]
    if opened is not None:
        if pair is not None:
            raise ValueError("unclosed short exit comparison")
        qty = opened["qty"]["compound"]
        pair = study["active"] = {
            "entryBar": t, "entryObservedAt": observed, "entry": opened["entry"],
            "initialStop": opened["stop"], "stop": opened["stop"],
            "qty": qty, "remainingQty": qty, "fundingPerBTC": 0.,
            "unverifiedFundingHours": [], "targetClose": 2 * opened["entry"] - opened["stop"],
            "partialPending": False, "triggerBar": None, "legs": []}
        if t >= study.get("givebackStartBar", float("inf")):
            pair["hourlyGiveback"] = {}
    if pair is None:
        return
    o, high, _, close = history[t]
    remaining = pair["remainingQty"]
    if remaining > 0:
        if t != pair["entryBar"]:
            pair["fundingPerBTC"] += o * rate
            if not known:
                pair["unverifiedFundingHours"].append(t)
        if o >= pair["stop"]:
            short_exit_leg(pair, remaining, o, t, observed, "gap_stop")
        else:
            if pair["partialPending"]:
                short_exit_leg(pair, pair["qty"] * 0.5, o, t, observed, "partial_next_open")
            if high >= pair["stop"]:
                short_exit_leg(pair, pair["remainingQty"], pair["stop"], t, observed, "stop")
        pair["partialPending"] = False
        if pair["remainingQty"] > 0:
            level = trail(history, t, -1)
            if pair["triggerBar"] is None and close <= pair["targetClose"]:
                pair["triggerBar"] = t
                pair["partialPending"] = True
                # Applies from the next opening tick, after the triggering bar closes.
                flat = pair["entry"] * (1 - FEE) / ((1 + FEE) * (1 + SLIP))
                level = min(level, flat)
            pair["stop"] = min(pair["stop"], level)
    # Same modeled exit cost as the primary book. Funding belongs only to the
    # quantity outstanding when each rate settled.
    fill = close * (1 + SLIP)
    pair["challengerRealizedNet"] = sum(leg["net"] for leg in pair["legs"])
    pair["challengerOpenNet"] = pair["remainingQty"] * (
        pair["entry"] - fill - FEE * (pair["entry"] + fill) + pair["fundingPerBTC"])
    if bot["position"] is not None:
        pair["fundingCompleteSoFar"] = not (pair["unverifiedFundingHours"]
                                             or bot["position"]["unverifiedFundingHours"])
        pair["controlOpenNet"] = bot["compound"]["equity"] - bot["compound"]["balance"]
        measure_giveback(pair, t, pair["controlOpenNet"], pair["fundingCompleteSoFar"])
        return
    control = bot["trades"][-1]
    if control["entryBar"] != pair["entryBar"] or pair["remainingQty"] != 0:
        raise ValueError("unmatched short exit comparison")
    pair["controlOpenNet"] = 0.
    pair["control"] = {field: control[field] for field in ("entryBar", "exitBar", "entry", "exit")}
    pair["control"].update({field: control[field]["compound"] for field in ("fees", "funding", "net")})
    pair["control"]["unverifiedFundingHours"] = control["unverifiedFundingHours"]
    complete = not pair["unverifiedFundingHours"] and not control["unverifiedFundingHours"]
    measure_giveback(pair, t, pair["control"]["net"], complete)
    pair["fundingComplete"] = complete
    pair["pairedNetDifference"] = (pair["challengerRealizedNet"] - pair["control"]["net"]
                                   if complete else None)
    pair["fundingCompleteSoFar"] = complete
    summary = study["summary"]
    summary["completedPairs"] += 1
    if complete:
        summary["fundingVerifiedPairs"] += 1
        summary["verifiedControlNet"] += pair["control"]["net"]
        summary["verifiedChallengerNet"] += pair["challengerRealizedNet"]
        summary["verifiedNetDifference"] += pair["pairedNetDifference"]
    study["pairs"].append(pair)
    # Keep detail size bounded while totals cover the whole prospective cohort.
    del study["pairs"][:-100]
    study["active"] = None


def main():
    now = int(time.time()*1000)
    end = now//HOUR*HOUR
    path = Path("previous.json")
    report = json.loads(path.read_text()) if path.exists() else cohort(now)
    if report["instrument"] != SYMBOL or report["version"] != 1:
        raise ValueError("incompatible cohort")
    # A saved legacy report proves the position existed by its timestamp.
    # A later refresh of the same candle cannot prove the first observation.
    for bot in report["bots"].values():
        pos = bot["position"]
        if pos and "entryObservedAt" not in pos and "entryKnownBy" not in pos:
            saved_at = report.get("asOf")
            if isinstance(saved_at, int) and pos["at"]+HOUR <= saved_at <= now:
                pos["entryKnownBy"] = saved_at
    first = report["cursor"]
    # Validate the feed on startup as well. Old bars are warmup only.
    bars = series(min(first,end)-WARMUP*HOUR,end)
    rates = funding(first,end) if first<end else {}
    schedules = report.get("fundingSchedules", [])
    quote, = read("public/funding-rate", instId=SYMBOL)
    observed, due = int(quote["ts"]), int(quote["fundingTime"])
    if quote["instId"] != SYMBOL or observed > now+60000 or due % HOUR:
        raise ValueError("invalid funding schedule")
    if observed < due and [observed, due] not in schedules:
        schedules.append([observed, due])
    if "longStopComparison" not in report:
        start = (now+HOUR-1)//HOUR*HOUR
        report["longStopComparison"] = dict(start=start, arms={
            name: cohort(start)["bots"]["Long"] for name in ("control", "protected")})
    if "shortExitComparison" not in report:
        report["shortExitComparison"] = new_short_exit_study(now)
    report["shortExitComparison"].setdefault("givebackStartBar", ((now+HOUR-1)//HOUR)*HOUR)
    study = report["longStopComparison"]
    for t in range(first,end,HOUR):
        for side,sign in (("Long",1),("Short",-1)):
            bot = report["bots"][side]
            rate, known = funding_for_hour(t, rates, schedules) if bot["position"] else (0., True)
            observed_at = int(time.time()*1000)
            opened = step(bot,bars,t,sign,rate,known,observed_at=observed_at, allow_entry=sign == -1)
            if sign == -1:
                compare_short_exit(report["shortExitComparison"], bot, opened, bars, t,
                                   rate, known, observed_at)
        if t >= study["start"]:
            for name, arm in study["arms"].items():
                rate, known = funding_for_hour(t, rates, schedules) if arm["position"] else (0., True)
                step(arm, bars, t, 1, rate, known, observed_at=int(time.time()*1000),
                     protect_gain=name == "protected", allow_entry=False)
        report["cursor"] = t+HOUR
    report["shortSizingComparison"] = short_sizing_comparison(report["bots"]["Short"]["trades"])
    report["fundingSchedules"] = [item for item in schedules if item[1] >= report["cursor"]]
    report["asOf"] = int(time.time()*1000)
    print(json.dumps(report,allow_nan=False))


if __name__=="__main__":
    main()
