"""Fixed forward BTC-USDT spot comparison. No order or private API access."""
from collections import deque
import json
import math
import statistics
import time

from okx_rejection_paper import read

START = 1795881600000  # 28 November 2026 16:00 UTC
BAR = 900000
FEE = .001
SLIP = .0003
MODEL_NEIGHBORS = 15


def candles(now, *, include_metadata=False):
    cursor = now
    bars = {}
    source_rows = {}
    first = START - 7 * 86400000
    while cursor > first:
        batch = read("market/history-candles", instId="BTC-USDT", bar="15m", after=cursor, limit=100)
        if not batch:
            break
        for t, o, h, l, c, *rest in batch:
            timestamp = int(t)
            if rest[-1] == "1" and first <= timestamp and timestamp+BAR <= now:
                values = tuple(map(float, (o,h,l,c)))
                bars[timestamp] = values
                source_rows[timestamp] = {
                    "timestamp": timestamp, "open": values[0], "high": values[1],
                    "low": values[2], "close": values[3], "closed": rest[-1] == "1",
                }
        older = min(int(row[0]) for row in batch)
        if older >= cursor:
            raise ValueError("pagination")
        cursor = older
    expected = list(range(first, now//BAR*BAR, BAR))
    if sorted(bars) != expected:
        raise ValueError("Incomplete 15m history")
    ordered_bars = [bars[t] for t in expected]
    if include_metadata:
        return ordered_bars, [source_rows[t] for t in expected]
    return ordered_bars


def features(window):
    changes = [abs(b[3]-a[3]) for a,b in zip(window,window[1:])]
    drift = abs(window[-1][3]-window[0][3])/max(sum(changes),1e-9)
    ranges = [(h-l)/c for _,h,l,c in window]
    volatility = statistics.median(ranges)
    shock = min(4, ranges[-1]/max(volatility,.00001))
    return drift, volatility, shock


def quotes(window, account, fixed, anchor):
    price = window[-1][3]
    share = account["btc"]*price/(account["cash"]+account["btc"]*price)
    drift, vol, shock = features(window)
    if fixed:
        step = anchor*.004
        level = math.floor((price-anchor)/step)
        bid = anchor+(level-1 if abs(price-(anchor+level*step))<1e-8 else level)*step
        ask = anchor+(level+1)*step
    else:
        if drift>.55 or shock>2.5 or vol<2*(FEE+SLIP):
            return []
        step = price*max(.0035, vol*.85)
        center = statistics.median([b[3] for b in window[-5:]])-(share-.5)*2*step
        bid, ask = min(price-step*.5,center-step), max(price+step*.5,center+step)
    buy = 25 if fixed else 25*min(1,(1-share)*2)
    sell = 25 if fixed else 25*min(1,share*2)
    wealth = account["cash"]+account["btc"]*price
    return [(1,bid,min(buy,max(0,(.75-share)*wealth))),
            (-1,ask,min(sell,max(0,(share-.25)*wealth)))]


def settle(account, orders, bar, scale, open_buys=None, *, count_sides=False, fill_counts=None):
    _,high,low,close = bar
    # Require penetration beyond the limit. Reserve both orders from pre-bar inventory.
    cash, btc = account["cash"], account["btc"]
    bought = 0.0
    for side,limit,size in orders:
        qty=size*scale/limit
        if qty<=0 or (side==1 and low>=limit*(1-SLIP)) or (side==-1 and high<=limit*(1+SLIP)):
            continue
        if side==1:
            qty=min(qty,cash/(limit*(1+FEE)))
        else:
            qty=min(qty,btc)
        if qty<=0:
            continue
        account["btc"]+=side*qty
        fee=qty*limit*FEE
        account["cash"]-=side*qty*limit+fee
        account["fees"]+=fee
        account["fills"]+=1
        if fill_counts is not None:
            fill_counts["buyFills" if side == 1 else "sellFills"] += 1
        if count_sides:
            account["buyFills" if side == 1 else "sellFills"] += 1
        if open_buys is not None:
            if side == 1:
                bought += qty
            else:
                remaining = qty
                while remaining > 0 and open_buys:
                    matched = min(remaining, open_buys[0])
                    remaining -= matched
                    open_buys[0] -= matched
                    if open_buys[0] <= 1e-14:
                        open_buys.popleft()
                        account["cycles"] += 1
    # Same-bar order sequence is unknown. Match sells only to earlier buys.
    if open_buys is not None and bought:
        open_buys.append(bought)
    return account["cash"]+account["btc"]*close


def compare_paused_quote(summary, account, orders, bar):
    # Reuse pre-bar inventory for each independent one-bar comparison.
    shadow = account.copy()
    held = account["cash"] + account["btc"] * bar[3]
    quoted = settle(shadow, orders, bar, 1)
    excess = round(quoted - held, 10)  # discard floating-point noise around a tie
    summary["pausedBars"] += 1
    summary["hypotheticalFillBars"] += int(shadow["fills"] > account["fills"])
    outcome = "positiveBars" if excess > 0 else "negativeBars" if excess < 0 else "tiedBars"
    summary[outcome] += 1
    summary["sumExcessUSDT"] += excess


def simulate(bars, *, include_accounts=False, compare_pauses=False, start=START, archive_at=None):
    cut=7*96
    # k-nearest-neighbor training examples: incremental one-bar quote P/L versus holding.
    examples=[]
    for i in range(16,min(cut,len(bars))):
        window=bars[i-16:i]
        price=window[-1][3]
        account={"btc":500/price,"cash":500,"fills":0,"fees":0.0}
        orders=quotes(window,account,False,price)
        held=500+account["btc"]*bars[i][3]
        gain=settle(account,orders,bars[i],1)-held
        if account["fills"]:
            drift,vol,shock=features(window)
            examples.append(((drift,vol*100,shock/4),gain))
    anchor=bars[min(len(bars),cut)-1][3]
    accounts={k:{"btc":500/anchor,"cash":500,"fills":0,"fees":0.0,"cycles":0,"equity":1000,"peak":1000,"drawdownFraction":0.,"drawdown":0}
              for k in ("fixed","adaptive","model")}
    open_buys = {name: deque() for name in accounts}
    decisions={"full":0,"half":0,"pause":0}
    pause_comparison = {
        "basis": "independent_full_size_quote_vs_hold_at_same_bar_close_after_fees",
        "pausedBars": 0, "hypotheticalFillBars": 0, "positiveBars": 0,
        "negativeBars": 0, "tiedBars": 0, "sumExcessUSDT": 0.0,
    }
    archive_fills = {
        period: {name: {"buyFills": 0, "sellFills": 0} for name in accounts}
        for period in ("lastBarBeforeCutoff", "sinceCutoff")
    }
    permitted_with_fill = 0
    for i in range(cut,len(bars)):
        window=bars[i-16:i]
        opened_at = start + (i-cut)*BAR
        period = None
        if archive_at is not None:
            if opened_at >= archive_at:
                period = "sinceCutoff"
            elif opened_at + BAR == archive_at:
                period = "lastBarBeforeCutoff"
        for name,a in accounts.items():
            orders=quotes(window,a,name=="fixed",anchor)
            if period == "sinceCutoff":
                orders = [order for order in orders if order[0] == -1]
            scale=1
            if name=="model" and orders:
                drift,vol,shock=features(window)
                x=(drift,vol*100,shock/4)
                near=sorted(examples,key=lambda e:math.dist(x,e[0]))[:MODEL_NEIGHBORS]
                score=statistics.mean(g for _,g in near) if len(near)==MODEL_NEIGHBORS else 0
                scale=1 if score>.02 else .5 if score>0 else 0
                decisions[{1:"full",.5:"half",0:"pause"}[scale]]+=1
                if compare_pauses and scale == 0:
                    compare_paused_quote(pause_comparison, a, orders, bars[i])
            fills_before = a["fills"]
            if period:
                equity = settle(a, orders, bars[i], scale, open_buys[name],
                                fill_counts=archive_fills[period][name])
            else:
                equity = settle(a, orders, bars[i], scale, open_buys[name])
            if name == "model" and a["fills"] > fills_before:
                permitted_with_fill += 1
            a["equity"]=equity
            a["peak"]=max(a["peak"],equity)
            a["drawdownFraction"]=max(a["drawdownFraction"],(a["peak"]-equity)/a["peak"])
            a["drawdown"]=max(a["drawdown"],a["peak"]-equity)
    hold_equity = 500 + (500 / anchor) * bars[-1][3]
    results = {}
    for name, account in accounts.items():
        results[name] = {key: round(account[key], 2) for key in ("equity", "drawdown", "fills", "cycles")}
        results[name]["drawdownFraction"] = account["drawdownFraction"]
        results[name]["fees"] = round(account["fees"], 6)
        results[name]["vsHold"] = round(account["equity"] - hold_equity, 2)
    report = {"accounts": results, "holdEquity": round(hold_equity, 2),
              "decisions":decisions,"trainingFills":len(examples),"bars":max(0,len(bars)-cut)}
    # Training examples are frozen for this cohort, so every model decision
    # sees the same number of available neighbors.
    insufficient = decisions["pause"] if len(examples) < MODEL_NEIGHBORS else 0
    report["modelGateBars"] = {
        "noAdaptiveQuote": report["bars"] - sum(decisions.values()),
        "insufficientNeighbors": insufficient,
        "nonpositiveScore": decisions["pause"] - insufficient,
        "full": decisions["full"], "half": decisions["half"],
        "permittedWithFill": permitted_with_fill,
        "permittedWithoutFill": decisions["full"] + decisions["half"] - permitted_with_fill,
    }
    if compare_pauses:
        pause_comparison["sumExcessUSDT"] = round(pause_comparison["sumExcessUSDT"], 10)
        report["modelPauseComparison"] = pause_comparison
    if archive_at is not None:
        report["archiveFills"] = {"cutoff": archive_at, **archive_fills}
    if include_accounts:
        report["accountStates"] = {name: dict(account) for name, account in accounts.items()}
    return report


def december_window(now, source_rows, archive_at=None):
    from btc_grid_window import BAR as WINDOW_BAR, END, START as WINDOW_START, TRAIN_START, TRAIN_BARS, evaluate

    scope = {
        "study": "1831-frozen-btc-spot-grid", "instrument": "BTC-USDT", "market": "spot", "bar": "15m",
        "startInclusive": WINDOW_START, "endExclusive": END,
        "barsCovered": 0, "barsExpected": TRAIN_BARS,
    }
    if archive_at is not None and WINDOW_START >= archive_at:
        return {**scope, "phase": "archived"}
    if now < WINDOW_START:
        return {**scope, "phase": "scheduled"}
    if now < WINDOW_START + WINDOW_BAR:
        return {**scope, "phase": "waiting"}

    as_of = min(now, END)
    document = {
        "instrument": "BTC-USDT", "market": "spot", "bar": "15m",
        "rows": [row for row in source_rows
                 if TRAIN_START <= row["timestamp"] < END and row["timestamp"] + WINDOW_BAR <= as_of],
    }
    report = evaluate(document, as_of, archive_at=archive_at)
    report["provisional"] = report["phase"] != "final"
    return report


def build_report(now, archive_at=None, prior=None):
    bars, source_rows = candles(now, include_metadata=True)
    report = simulate(bars, compare_pauses=True, archive_at=archive_at, include_accounts=archive_at is not None)
    report.update(asOf=now, lastClose=START+report["bars"]*BAR if report["bars"] else None,
                  phase="planned" if now<START else "running")
    window_boundary = archive_at
    if prior is not None:
        previous_window = prior.get("decemberWindow", {})
        window_boundary = min(archive_at, previous_window.get("archiveAt", previous_window.get("valuationAt", 0)))
    if prior is not None and previous_window.get("phase") == "final":
        report["decemberWindow"] = previous_window
    else:
        report["decemberWindow"] = december_window(now, source_rows, window_boundary)
        if window_boundary is not None:
            report["decemberWindow"]["archiveAt"] = window_boundary
    from btc_grid_decline import report as decline_report
    report["fixedGridBuyPause"] = decline_report(source_rows, now, archive_at,
                                               prior.get("fixedGridBuyPause", {}) if prior is not None else None)
    return report


if __name__=="__main__":
    from pathlib import Path
    from btc_paper_archive import cutoff_from_snapshot
    now = int(time.time()*1000)
    prior = json.loads(Path("previous.json").read_text())
    cutoff = cutoff_from_snapshot(prior, "lastClose", BAR)
    result = build_report(now, cutoff, prior)
    result.update(archiveAt=cutoff, phase="manage_only")
    print(json.dumps(result, indent=2, allow_nan=False))
