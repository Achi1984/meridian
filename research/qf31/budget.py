"""Offline QF31–39. No account, order or bot interface."""
from collections import defaultdict
from dataclasses import dataclass
from itertools import groupby
from pathlib import Path
from statistics import mean
import csv, hashlib, json, math

ROOT = Path(__file__).resolve().parents[1]
NAMES = {'algo-120/V12.61':'ALGO-120','algo-240/V12.67':'ALGO-240',
         'wld-breakout-forward/baseline':'WLD'}
LIMIT = 1000.
HOUR = 3600000


@dataclass(frozen=True)
class Trade:
    arm: str
    start: int
    end: int
    known: int
    net: float
    cost: float

    @property
    def nominal(self):
        return 100. if self.arm=='WLD' else 1000.


def rows(path,digest):
    raw = (ROOT/path).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=digest:
        raise ValueError('input changed: '+path)
    return list(csv.DictReader(raw.decode().splitlines()))


def read():
    legs = rows('ts61/legs.csv','44ff0f0560cb3c30b31c80cadb376924632caf2c260bf86144bd6e83b604c03d')
    pnl = rows('ts51/data/exits.csv','08aacc011cd93e7a39089e240f2a50c62a2453c836ee959d89a1558cf7c7b507')
    starts = {(r['strategy'],r['start']):r for r in legs if r['leg']=='entry'}
    stops = {(r['strategy'],int(r['model'])):r for r in legs if r['leg']=='exit'}
    opened = [r for r in legs if r['leg']=='open']
    if (len(starts),len(stops),len(opened),len(pnl)) != (39,39,1,39):
        raise ValueError('unmatched legs')
    out = []
    for r in pnl:
        arm,t = NAMES[r['strategy_id']],int(r['exit_ms'])
        exit_leg = stops.pop((arm,t))
        entry = starts.pop((arm,exit_leg['start']))
        start = int(entry['model'])
        end = t+(1800000 if arm=='WLD' else 0)
        known = max(end,int(exit_leg['receipt_or_log']),int(entry['receipt_or_log']))
        if start>=end or int(entry['side'])!=-int(exit_leg['side']):
            raise ValueError('invalid span')
        drag = sum(float(r[k] or 0) for k in ('entry_fee','exit_fee','fees','slippage'))
        funding,net = float(r['funding_paid']),float(r['net'])
        if not math.isclose(float(r['gross'])-drag-funding,net,abs_tol=1e-9):
            raise ValueError('net mismatch')
        out.append(Trade(arm,start,end,known,net,drag+max(0,funding)))
    if int(opened[0]['start'])<max(t.end for t in out):
        raise ValueError('open position overlaps replay')
    return out,dict(arm=opened[0]['strategy'],start=int(opened[0]['start']),nominal=100.,net=None)


def multiplier(trades,arm,now):
    v = .01**2
    known = [r for r in trades if r.arm==arm and r.known<now]
    for r in sorted(known,key=lambda x:(x.known,x.end)):
        v = .94*v+.06*(r.net/r.nominal)**2
    return min(1.,.01/math.sqrt(v))


def allocate(trades,ewma,cap):
    positions = {}
    for now,batch in groupby(sorted(trades,key=lambda x:x.start),key=lambda x:x.start):
        active = sum(t.nominal*f for t,f in positions.items() if t.end>now)
        requests = {t:multiplier(trades,t.arm,now) if ewma else 1. for t in batch}
        total = sum(t.nominal*f for t,f in requests.items())
        remaining = LIMIT-active
        if remaining < 1e-8:
            remaining = 0.
        scale = min(1.,remaining/total) if cap else 1.
        positions.update({t:f*scale for t,f in requests.items()})
    return positions


def exposure(pos):
    times = sorted({u for t in pos for u in (t.start,t.end)})
    peak = algo_peak = over = both = triple = 0
    for a,b in zip(times,times[1:]):
        live = [(t.arm,t.nominal*f) for t,f in pos.items() if t.start<=a<t.end and f>0]
        gross = sum(v for _,v in live)
        peak = max(peak,gross)
        algo_peak = max(algo_peak,sum(v for k,v in live if k.startswith('ALGO')))
        if gross>LIMIT+1e-8:
            over += b-a
        arms = {k for k,_ in live}
        if {'ALGO-120','ALGO-240'}<=arms:
            both += b-a
            if 'WLD' in arms:
                triple += b-a
    return dict(peak=peak,algo_peak=algo_peak,over_hours=over/HOUR,
                both_hours=both/HOUR,triple_hours=triple/HOUR)


def path(pairs):
    events = defaultdict(float)
    for t,v in pairs:
        events[t] += v
    level = high = dd = streak = longest = 0
    underwater = None
    recovered = []
    for t,v in sorted(events.items()):
        level += v
        streak = streak+1 if v<0 else 0
        longest = max(longest,streak)
        dd = max(dd,high-level)
        if level>=high:
            if underwater is not None:
                recovered.append((t-underwater)/HOUR)
            underwater = None
            high = level
        elif underwater is None:
            underwater = t
    return dict(net=level,max_closed_dd=dd,loss_run=longest,
                recovery_hours=recovered,unrecovered=underwater is not None,
                open_recovery_hours=None if underwater is None else (max(events)-underwater)/HOUR)


def quality(ts):
    values = [t.net for t in sorted(ts,key=lambda t:t.known)]
    history = []
    for i in range(10,len(values)+1):
        a,b = mean(values[i-10:i-5]),mean(values[i-5:i])
        history.append(dict(n=i,previous=a,recent=b,warning=b<0 and b<a))
    return dict(n=len(ts),history=history,latest=history[-1] if history else None)


def evaluate(pos):
    def stats(sub):
        return dict(closed=path((t.end,t.net*f) for t,f in sub.items() if f>0),
                    stress=path((t.end,(t.net-t.cost)*f) for t,f in sub.items() if f>0),
                    sum_nominal=sum(t.nominal*f for t,f in sub.items() if f>0),
                    skipped=sum(f==0 for f in sub.values()),
                    reduced=sum(0<f<1-1e-10 for f in sub.values()))
    return dict(exposure=exposure(pos),total=stats(pos),
                arms={k:stats({t:f for t,f in pos.items() if t.arm==k}) for k in NAMES.values()})


def run():
    trades,opened = read()
    result = dict(open_excluded=opened,quality={},scenarios={})
    for k in NAMES.values():
        result['quality'][k] = quality([t for t in trades if t.arm==k])
    audit = [dict(arm=t.arm,start=t.start,end=t.end,known=t.known,net=t.net,cost=t.cost) for t in trades]
    for label,ewma,cap in [('original',False,False),('ewma',True,False),
                           ('limit',False,True),('joint',True,True)]:
        pos = allocate(trades,ewma,cap)
        result['scenarios'][label] = evaluate(pos)
        for t,row in zip(trades,audit):
            row[label] = pos[t]*t.nominal
    return result,audit


if __name__=='__main__':
    result,audit = run()
    print(json.dumps(result,indent=2,allow_nan=False))
    with open(Path(__file__).with_name('allocation.csv'),'w',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=audit[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(audit)
