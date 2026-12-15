"""Hourly BTC paper comparison using confirmed 4h pivots and next-bar model fills."""
import json
import time
from math import isfinite
from pathlib import Path
from statistics import median
from okx_rejection_paper import read

H = 3600000
FEE, SLIP = .0008, .0005


def candles(start, end):
    data = {}
    cursor = end
    while cursor > start:
        rows = read("market/history-candles", instId="BTC-USDT-SWAP", bar="1H", after=cursor, limit=100)
        if not rows:
            break
        oldest = min(int(r[0]) for r in rows)
        if oldest >= cursor:
            raise ValueError("pagination stalled")
        for row in rows:
            t = int(row[0])
            if start <= t < end and row[-1] == "1":
                o,h,l,c = map(float,row[1:5])
                if not all(isfinite(x) for x in (o,h,l,c)) or not 0<l<=min(o,c)<=max(o,c)<=h:
                    raise ValueError("invalid candle")
                turnover=float(row[7])
                if not isfinite(turnover) or turnover<0:
                    raise ValueError("invalid turnover")
                data[t] = (o,h,l,c,turnover)
        cursor = oldest
    return data


def pivots(bars):
    highs, lows = [], []
    for i in range(2,len(bars)-2):
        neighbors = bars[i-2:i]+bars[i+1:i+3]
        if all(bars[i][1]>b[1] for b in neighbors):
            highs.append((i,bars[i][1]))
        if all(bars[i][2]<b[2] for b in neighbors):
            lows.append((i,bars[i][2]))
    return highs,lows


def setup(history, kind):
    # Exclude the signal bar from the structure used to define the zone.
    past = history[:-1]
    bars = [(g[0][0],max(b[1] for b in g),min(b[2] for b in g),g[-1][3])
            for i in range(0,len(past)-3,4) for g in [past[i:i+4]]]
    highs,lows = pivots(bars)
    if min(len(highs),len(lows))<2:
        return
    direction = 0
    if highs[-1][1]>highs[-2][1] and lows[-1][1]>lows[-2][1] and highs[-1][0]>lows[-1][0]:
        direction = 1
        origin,extreme = lows[-1][1],highs[-1][1]
    elif highs[-1][1]<highs[-2][1] and lows[-1][1]<lows[-2][1] and lows[-1][0]>highs[-1][0]:
        direction = -1
        origin,extreme = highs[-1][1],lows[-1][1]
    if not direction:
        return
    o,hi,lo,c = history[-1][:4]
    d = direction
    if d*(c-o)<=0 or d*(extreme-origin)<=0:
        return
    # Invalidate an impulse if its origin was breached since the confirmed extreme.
    idx = highs[-1][0] if d==1 else lows[-1][0]
    post = history[(idx+1)*4:]
    if any((b[2]<=origin if d==1 else b[1]>=origin) for b in post):
        return
    if kind=="fib":
        mid = extreme-(extreme-origin)*.50
        deep = extreme-(extreme-origin)*.618
        hit = lo<=mid and hi>=deep if d==1 else hi>=mid and lo<=deep
        if not hit or d*(c-mid)<=0:
            return
    else:
        # Conventional pullback to the trailing 20-hour simple moving average.
        mean = sum(b[3] for b in past[-20:])/20
        if not lo<=mean<=hi or d*(c-mean)<=0:
            return
    return d,origin,extreme


def open_trade(arm, signal, opening, t):
    d,stop,extreme = signal
    key = [d,stop,extreme]
    entry = opening*(1+d*SLIP)
    distance = d*(entry-stop)
    if arm.get("lastImpulse")==key or not 0<distance<=entry*.10:
        return
    stop_fill = stop*(1-d*SLIP)
    unit_risk = d*(entry-stop_fill)+FEE*(entry+stop_fill)
    sizes = {}
    for name,balance in arm["balances"].items():
        budget = .005*balance if name=="compound" else 5
        sizes[name] = min(budget/unit_risk, .05*balance*2/entry)
    if min(sizes.values())<=0:
        return
    arm.update(lastImpulse=key, position=dict(d=d,entry=entry,stop=stop,risk=unit_risk,
               remaining=1,stage=0,at=t,sizes=sizes,fills=[]))


def fill(arm, raw, fraction, reason, t):
    p=arm["position"]
    exit_price=raw*(1-p["d"]*SLIP)
    unit=p["d"]*(exit_price-p["entry"])-FEE*(p["entry"]+exit_price)
    pnl={k:q*fraction*unit for k,q in p["sizes"].items()}
    for k,delta in pnl.items():
        arm["balances"][k]+=delta
    p["fills"].append(dict(bar=t,price=exit_price,fraction=fraction,reason=reason,pnl=pnl))
    p["remaining"]=round(p["remaining"]-fraction,8)
    if not p["remaining"]:
        if "volumeMultiple" in p and p["volumeMultiple"] is not None:
            group="high" if p["volumeMultiple"]>=1.5 else "ordinary"
            totals=arm.setdefault("volumeResearch",{}).setdefault(group,dict(closed=0,fixedPnl=0.))
            totals["closed"]+=1
            totals["fixedPnl"]+=sum(f["pnl"]["fixed"] for f in p["fills"])
        arm["closed"]+=1
        arm["trades"]=(arm["trades"]+[arm.pop("position")])[-50:]


def manage(arm, bar, t, trailing):
    p=arm["position"]
    d=p["d"]
    o,hi,lo,_=bar[:4]
    if p["stage"]==2 and trailing is not None:
        p["stop"]=max(p["stop"],trailing) if d==1 else min(p["stop"],trailing)
    adverse=lo if d==1 else hi
    favorable=hi if d==1 else lo
    if d*(adverse-p["stop"])<=0:
        fill(arm,min(o,p["stop"]) if d==1 else max(o,p["stop"]),p["remaining"],"stop",t)
        return
    for stage in range(p["stage"]+1,3):
        frac=.4 if stage==1 else .3
        # Solve for a target realizing stage times the original risk per BTC after costs.
        target=(p["entry"]*(1+d*FEE)+d*stage*p["risk"])/((1-d*FEE)*(1-d*SLIP))
        if d*(favorable-target)<0:
            break
        fill(arm,target,frac,"tp"+str(stage),t)
        p["stage"]=stage
        if stage==1:
            p["stop"]=p["entry"]*(1+d*FEE)/((1-d*FEE)*(1-d*SLIP))
            if d*(adverse-p["stop"])<=0:
                fill(arm,p["stop"],p["remaining"],"ambiguousBreakeven",t)
                return


def report(old,end, *, allow_entries=True):
    if not allow_entries and not any(arm.get("position") for arm in old.get("arms", {}).values()):
        if not old:
            raise ValueError("missing archived Fib swing checkpoint")
        return dict(old, phase="archived")
    cursor=old.get("cursor",end)
    state=old or dict(start=end+H,arms={k:dict(balances=dict(compound=1000.,fixed=1000.),
                  closed=0,trades=[]) for k in ("fib","pullback")})
    first=(cursor-400*H)//(4*H)*(4*H)
    data=candles(first,end)
    # A missing bar aborts publication so retries resume from the same cursor.
    for t in range(first,end,H):
        if t not in data:
            raise ValueError("missing hourly candle "+str(t))
    for t in range(max(cursor,state["start"]),end,H):
        start=(t-392*H)//(4*H)*(4*H)
        history=[data[i] for i in range(start,t,H)]
        highs,lows=pivots(history[-40:])
        for kind,arm in state["arms"].items():
            if allow_entries and not arm.get("position"):
                signal=setup(history,kind)
                if signal:
                    open_trade(arm,signal,data[t][0],t)
                    if arm.get("position"):
                        baseline=median(b[4] for b in history[-21:-1])
                        arm["position"]["volumeMultiple"]=history[-1][4]/baseline if baseline>0 else None
            if arm.get("position"):
                points=lows if arm["position"]["d"]==1 else highs
                manage(arm,data[t],t,points[-1][1] if points else None)
    state.update(cursor=end,asOf=int(time.time()*1000),phase="running" if allow_entries else "exit_only",
                 instrument="BTC-USDT-SWAP",basis="Realized paper USDT before funding")
    return state


if __name__=="__main__":
    previous=Path("prior-fib.json")
    print(json.dumps(report(json.loads(previous.read_text()) if previous.exists() else {},
                            int(time.time()*1000)//H*H, allow_entries=False),allow_nan=False))
