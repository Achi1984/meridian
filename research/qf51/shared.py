"""QF51–56. Frozen shadow diagnostics, no order interface."""
from collections import defaultdict
from itertools import groupby
from pathlib import Path
import csv, json, math, sys
from collect_marks import MIN, required

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'qf41'))
import replay as prior

BUDGET = 10.
CAP = BUDGET/(.05+.005)


def allocate(trades):
    """Allocate simultaneously, retaining previous reservations until model end."""
    out = {}
    lots = {}
    for now,batch in groupby(sorted(trades,key=lambda t:t['start']),key=lambda t:t['start']):
        used = [(asset,n) for (asset,_),(end,n) in lots.items() if end>now and n>0]
        free = CAP-math.fsum(n for _,n in used)
        if free < 1e-8:
            free = 0.
        requests = defaultdict(list)
        for t in batch:
            requests[t['asset']].append(t)
        totals = {a:0. if any(k==a for k,_ in used) else max(t['sizes']['ewma'] for t in r)
                  for a,r in requests.items()}
        demand = math.fsum(totals.values())
        scale = min(1.,free/demand) if demand else 0.
        for a,items in requests.items():
            total = math.fsum(t['sizes']['ewma'] for t in items)
            for t in items:
                k = t['arm'],now
                if k in out or total<=0 or t['end']<=now:
                    raise ValueError('invalid reservation')
                out[k] = totals[a]*scale*t['sizes']['ewma']/total
                lots[a,k] = t['end'],out[k]
    return out


def latch(blocked,active,pnl):
    """Lock breached exposure until all arms flat. Unknown never unlocks."""
    if active is None or pnl is None or set(active)!=set(pnl) or any(
            not math.isfinite(x) for x in pnl.values()):
        return blocked,None
    if not active:
        return False,False
    by_asset = defaultdict(float)
    for arm,asset in active.items():
        by_asset[asset] += pnl[arm]
    hit = min(*by_asset.values(),math.fsum(pnl.values()))<=-BUDGET
    return blocked or hit,hit


def marks():
    prior.check(HERE/'marks.csv','455e3dd1ad7a52fc544b1de916bed3376005963f7ff3983b8716ccafe2e9fb85')
    data = {}
    with (HERE/'marks.csv').open() as f:
        for r in csv.DictReader(f):
            k = r['asset'],int(r['ms'])
            o,h,l,c = [float(r[x]) for x in ['open','high','low','close']]
            if k in data or not all(math.isfinite(x) for x in (o,h,l,c)) or not 0<l<=min(o,c)<=max(o,c)<=h:
                raise ValueError(k)
            data[k]=c
    if set(data)!=required():
        raise ValueError('mark coverage')
    return data


def evaluate(ts,bars,mark,mode):
    events = defaultdict(lambda: ({},[]))
    assets = {t['arm']:t['asset'] for t in ts}
    peak = cost = total = 0.
    with (HERE.parent/'qf31/allocation.csv').open() as f:
        extra = {(r['arm'],int(r['start'])):float(r['cost']) for r in csv.DictReader(f)}
    for t in ts:
        n = t['sizes'][mode]
        if n<=0:
            continue
        fraction = n/t['sizes']['original']
        cost += extra[t['arm'],t['start']]*fraction
        total += n
        end,_ = prior.terminal(t,bars)
        events[end][1].append(t['net']*fraction)
        for m in range(t['start'],end-MIN,MIN):
            p = mark[t['asset'],m]
            events[m+MIN][0][t['arm']] = t['side']*n*(p/t['fill']-1)
    result = prior.path(events)
    worst = {'ALGO':0.,'WLD':0.}
    blocked = False
    hits = locks = 0
    breaches = []
    for m,(values,_) in sorted(events.items()):
        for asset in worst:
            worst[asset] = max(worst[asset],-math.fsum(x for k,x in values.items() if assets[k]==asset))
        before = blocked
        blocked,hit = latch(blocked,{k:assets[k] for k in values},values)
        if blocked and not before:
            breaches.append(m)
        hits += int(hit)
        locks += int(blocked)
    times = sorted({t[k] for t in ts for k in ('start','end')})
    for m in times:
        peak = max(peak,math.fsum(t['sizes'][mode] for t in ts if t['start']<=m<t['end']))
    result.update(worst_asset=worst,breach_ms=breaches,hit_minutes=hits,locked_minutes=locks,
                  sum_entries=total,peak=peak,stress_net=result['net']-cost,
                  shock=prior.stress(peak),zero_buffer_shock=1000/peak-.015)
    return result


def build():
    bars,mark = prior.prices(),marks()
    ts = list(prior.inputs())
    sizes = allocate(ts)
    detail = []
    for t in ts:
        k = t['arm'],t['start']
        t['sizes']['shared'] = sizes[k]
        detail.append(dict(arm=k[0],start=k[1],lot=t['asset']+'-'+str(k[1]),end=t['end'],
                           request=t['sizes']['ewma'],joint=t['sizes']['joint'],shared=sizes[k]))
    results = {m:evaluate(ts,bars,mark,m) for m in ['joint','shared']}
    return results,detail


if __name__=='__main__':
    result,detail = build()
    with (HERE/'lots.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=detail[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(detail)
    print(json.dumps(result,indent=2,allow_nan=False))
