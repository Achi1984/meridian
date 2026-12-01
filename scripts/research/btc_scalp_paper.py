"""BTC spot-price long/short paper proxy on BTC-USDT-SWAP one-minute OHLCV."""
import json
import time
from datetime import datetime, timezone
from math import isfinite
from pathlib import Path
from statistics import median
from compare_btc_scalp_timeouts import FEE, IMPACT, NOTIONAL_USDT, compare_report
from okx_rejection_paper import read

M = 60_000


def candles(start,end):
    data={}
    cursor=end
    while cursor>start:
        batch=read("market/history-candles",instId="BTC-USDT-SWAP",bar="1m",after=cursor,limit=100)
        if not batch:
            break
        oldest=min(int(r[0]) for r in batch)
        if oldest>=cursor:
            raise ValueError("stalled pagination")
        for r in batch:
            t=int(r[0])
            if start<=t<end and r[-1]=="1":
                o,h,l,c,v=map(float,(r[1],r[2],r[3],r[4],r[7]))
                if not all(map(isfinite,(o,h,l,c,v))) or not 0<l<=min(o,c)<=max(o,c)<=h or v<0:
                    raise ValueError("invalid minute")
                data[t]=(o,h,l,c,v)
        cursor=oldest
    return data


def signal(history):
    prior,bar=history[:-1],history[-1]
    normal=median(b[4] for b in prior)
    if normal<=0 or bar[4]<2*normal:
        return 0
    if bar[3]>max(b[1] for b in prior):
        return 1
    if bar[3]<min(b[2] for b in prior):
        return -1
    return 0


def new_activity_comparison(start):
    return dict(start=start, lookbackMinutes=20, minRangeFraction=2*(FEE+IMPACT),
                basis="modeled_minute_replay_before_funding", delayedEntriesExcluded=0,
                qualifying=dict(entries=0, closed=0, modeledNetUSDT=0.0),
                skipped=dict(entries=0, closed=0, modeledNetUSDT=0.0),
                paired=dict(closed=0, baselineNetUSDT=0.0, filteredNetUSDT=0.0,
                            differenceUSDT=0.0))


def activity_decision(study, history, observed_at):
    # The signal candle has closed. The entry candle is not part of this window.
    window = history[-study["lookbackMinutes"]:]
    high = max(bar[1] for bar in window)
    low = min(bar[2] for bar in window)
    last_close = window[-1][3]
    fraction = (high-low)/last_close
    return dict(observedAt=observed_at, high=high, low=low, lastClose=last_close,
                rangeFraction=fraction, minRangeFraction=study["minRangeFraction"],
                cohort="qualifying" if fraction >= study["minRangeFraction"] else "skipped")


def step(state,t,bar,side,hold_minutes=10, entry_timing=None, activity=None):
    o,h,l,c,_=bar
    if "position" not in state and side and t>=state["nextEntry"]:
        entry=o*(1+side*IMPACT)
        state["position"]=dict(at=t,entry=entry,side=side)
        if entry_timing is not None:
            state["position"]["entryTiming"]=entry_timing
        if activity is not None:
            state["position"]["activityFilterDecision"] = activity
            state["activityFilterComparison"][activity["cohort"]]["entries"] += 1
        audit=state.get("quoteAudit",{})
        for sample in reversed(audit.get("signals",[])):
            if sample["signalClose"]<t:
                break
            if sample["signalClose"]==t and sample["side"]==side and sample["timely"]:
                # Positive means worse for the trader in either direction.
                bps=side*(sample["entryQuote"]-entry)/entry*10000
                sample.update(modelEntry=entry,adverseBps=bps)
                audit["matchedEntries"]=audit.get("matchedEntries",0)+1
                audit["sumAdverseBps"]=audit.get("sumAdverseBps",0.0)+bps
                break
    pos=state.get("position")
    if not pos:
        return
    d,entry=pos["side"],pos["entry"]
    stop,target=entry*(1-d*.0035),entry*(1+d*.008)
    if (l<=stop if d==1 else h>=stop):
        raw=min(stop,o) if d==1 else max(stop,o)
        reason="stop"
    elif (h>=target if d==1 else l<=target):
        raw,reason=target,"target"
    elif t+M-pos["at"]>=hold_minutes*M:
        raw,reason=c,"timeout"
    else:
        return
    exit_price=raw*(1-d*IMPACT)
    pnl=NOTIONAL_USDT/entry*(d*(exit_price-entry)-FEE*(entry+exit_price))
    if entry_timing is not None:
        timing=pos.get("entryTiming","unknown")
        totals=state.setdefault("entryTimingResults",{}).setdefault(timing,dict(closed=0,pnl=0.0))
        totals["closed"]+=1
        totals["pnl"]+=pnl
    decision = pos.get("activityFilterDecision")
    if decision is not None:
        study = state["activityFilterComparison"]
        cohort = study[decision["cohort"]]
        cohort["closed"] += 1
        cohort["modeledNetUSDT"] += pnl
        qualifying, skipped = study["qualifying"], study["skipped"]
        study["paired"] = dict(closed=qualifying["closed"]+skipped["closed"],
                               baselineNetUSDT=qualifying["modeledNetUSDT"]+skipped["modeledNetUSDT"],
                               filteredNetUSDT=qualifying["modeledNetUSDT"],
                               differenceUSDT=-skipped["modeledNetUSDT"])
    state["balance"]+=pnl
    state["closed"]+=1
    state["trades"]=(state["trades"]+[dict(**pos,exitBar=t,exit=exit_price,reason=reason,pnl=pnl)])[-100:]
    state["nextEntry"]=t+6*M
    del state["position"]


def report(old,now):
    end=now//M*M
    state=old or dict(start=end+M,cursor=end,balance=1000.,closed=0,trades=[],nextEntry=end+M,minutes=0)
    if end < state["cursor"]:
        raise ValueError("clock behind published cursor")
    stats=state.setdefault("coverage",dict(timely=0,delayed=0,unclassified=state["minutes"],
                                          signals=0,entries=0,blockedOpen=0,blockedCooldown=0))
    if "activityFilterComparison" not in state:
        state["activityFilterComparison"] = new_activity_comparison(end+M)
    study = state["activityFilterComparison"]
    first=max(state["start"],state["cursor"])
    pair=state.setdefault("timeoutComparison",dict(start=end,arms={
        str(n):dict(balance=1000.,closed=0,trades=[],nextEntry=end) for n in (10,20)}))
    if first<end:
        data=candles(first-21*M,end)
        observed=max(now,int(time.time()*1000))
        # Compare with the signal candle close (t), not the exit/fill candle close (t+M).
        # Every modeled entry is still a replay, including observations within two minutes.
        batch=dict(firstSignalClose=first,lastSignalClose=end-M,observedAt=observed,timely=0,delayed=0)
        for t in range(first,end,M):
            history=[data[t-i*M] for i in range(21,0,-1)]
            side=signal(history)
            bucket="timely" if observed-t <= 2*M else "delayed"
            batch[bucket]+=1
            stats[bucket]+=1
            activity = None
            if side:
                stats["signals"]+=1
                if "position" in state:
                    stats["blockedOpen"]+=1
                elif t < state["nextEntry"]:
                    stats["blockedCooldown"]+=1
                else:
                    stats["entries"]+=1
                    if t >= study["start"]:
                        if bucket == "timely":
                            activity = activity_decision(study, history, observed)
                        else:
                            study["delayedEntriesExcluded"] += 1
            step(state,t,data[t],side,entry_timing=bucket,activity=activity)
            if t>=pair["start"]:
                for duration, arm in pair["arms"].items():
                    step(arm,t,data[t],side,int(duration))
        state["lastBatch"]=batch
        state["minutes"]+=(end-first)//M
    state.update(cursor=end,asOf=now,phase="running",basis="Minute replay, realized USDT before funding")
    pair["paired"] = compare_report(
        state, datetime.fromtimestamp(pair["start"] / 1000, timezone.utc),
        datetime.fromtimestamp(state["cursor"] / 1000, timezone.utc),
    )
    return state


def peak_pnl(trade, bars):
    entry, side = trade["entry"], trade["side"]
    def net(raw):
        exit_price = raw*(1-side*IMPACT)
        return NOTIONAL_USDT/entry*(side*(exit_price-entry)-FEE*(entry+exit_price))

    best = upper = trade["pnl"]
    for t in range(trade["at"], trade["exitBar"]+M, M):
        opening, high, low, _, _ = bars[t]
        favorable = high if side==1 else low
        if t == trade["exitBar"] and trade["reason"] == "target":
            break  # The position ends at the modeled target.
        if t == trade["exitBar"] and trade["reason"] == "stop":
            stop = entry*(1-side*.0035)
            if side*(opening-stop)>0:
                best = max(best, net(opening))
                target = entry*(1+side*.008)
                upper = max(upper, min(net(favorable),net(target)))
            break
        best = max(best, net(favorable))
    return dict(netLower=best, netUpper=max(best,upper), givebackLower=best-trade["pnl"])


def measure_peaks(state):
    for trade in state["trades"]:
        if "peak" in trade:
            continue
        try:
            bars=candles(trade["at"], trade["exitBar"]+M)
            trade["peak"]=peak_pnl(trade,bars)
        except (KeyError, IndexError, ValueError, OSError, RuntimeError):
            continue  # Leave incomplete measurements eligible for the next run.


def observe_quote(state):
    """Sample the most recent confirmed minute once per run, independently of replay fills."""
    from short_radar import book

    audit=state.setdefault("quoteAudit",dict(samples=0,timely=0,signalsWithQuote=0,errors=0,signals=[]))
    now=int(time.time()*1000)
    close=now//M*M
    # Leave time for the confirmed candle and a post-decision order book.
    if now-close>3000 or audit.get("last",{}).get("signalClose")==close:
        close+=M
    wait_ms=close+750-now
    if wait_ms>0:
        time.sleep(wait_ms/1000)
    if audit.get("last",{}).get("signalClose")==close:
        return
    try:
        data=candles(close-21*M,close)
        # The venue can publish the confirmed candle just after the minute turns.
        while close-M not in data and int(time.time()*1000)<close+6000:
            time.sleep(.4)
            data=candles(close-21*M,close)
        side=signal([data[t] for t in range(close-21*M,close,M)])
        decision=int(time.time()*1000)
        for attempt in range(3):
            try:
                quote=book("BTC-USDT-SWAP",decision)
                break
            except ValueError:
                if attempt==2:
                    raise
                time.sleep(.3)
        timely=0<=quote["observedAt"]-close<=10000
        sample=dict(signalClose=close,decisionAt=decision,side=side,timely=timely,**quote)
        audit["last"]=sample
        audit["samples"]+=1
        audit["timely"]+=int(timely)
        if side and timely:
            audit["signalsWithQuote"]+=1
            audit["signals"]=(audit["signals"]+[dict(sample,entryQuote=quote["ask"] if side==1 else quote["bid"])])[-100:]
        audit.pop("lastError",None)
    except (KeyError, IndexError, ValueError, OSError, RuntimeError) as exc:
        audit["errors"]+=1
        audit["lastError"]=dict(signalClose=close,reason=type(exc).__name__)


if __name__=="__main__":
    p=Path("prior-scalp.json")
    state=report(json.loads(p.read_text()) if p.exists() else {},int(time.time()*1000))
    observe_quote(state)
    measure_peaks(state)
    print(json.dumps(state,allow_nan=False))
