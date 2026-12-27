"""M20.121–125. First tradable observations and subsequent outcomes, offline."""
from collections import defaultdict
import csv
from datetime import datetime, timezone
from hashlib import sha256
from math import isclose, isfinite
from pathlib import Path
from statistics import median
import sys
import risk51

BASELINE = 'fe6f51a88fa10d3c5017a8bff12fd156d81bd492ca845b84946d15ff9e655e94'
Q = 900000


def classify(marks):
    """Last observation is scheduled exit. First hit must precede it."""
    if not marks or not all(isfinite(x) for _,x in marks):
        raise ValueError('invalid observations')
    if any(a[0]>=b[0] for a,b in zip(marks,marks[1:])):
        raise ValueError('unordered marks')
    activation = next(((t,v) for t,v in marks[:-1] if v>=.01),None)
    result = dict(activation=None,continuation=None,first_pct=None,pullback=None,
                  recovered=None,final_pct=marks[-1][1]*100)
    if activation is None:
        return result
    at,first = activation
    hit = next((t for t,v in marks if t>at and v<=.005),None)
    final = marks[-1][1]
    result.update(activation=at,continuation=final>first,first_pct=first*100,
                  pullback=hit,recovered=None if hit is None else final>first)
    return result


def returns(prices,rates,a,b,bp):
    """Per unit of capital. Funding on settlements strictly after the entry."""
    if a%Q or b%Q or a>=b or bp not in (7,14):
        raise ValueError('time grid')
    paid=0.
    p0=prices[a]
    if not p0 or not 0<p0<float('inf'):
        raise ValueError('entry price')
    for t in range(a+Q,b+1,Q):
        p=prices.get(t)
        if not p or not 0<p<float('inf'):
            raise ValueError('unobserved price')
        ratio=p/p0
        paid+=rates.get(t,0.)*ratio
        yield t,(ratio-1)-(1+ratio)*bp/10000-paid


def details(root,fixed):
    raw=fixed.read_bytes()
    if sha256(raw).hexdigest()!=BASELINE:
        raise ValueError('baseline changed')
    seen=set()
    for r in csv.DictReader(raw.decode().splitlines()):
        if r['base']!='183_half' or r['sleeve']!='long':
            continue
        era,bp,s=r['era'],int(r['bp']),r['symbol']
        a,b=int(r['entry']),int(r['exit'])
        key=(era,bp,s,a)
        if s=='ALGO' or key in seen:
            raise ValueError('unexpected leg')
        seen.add(key)
        prices,rates=risk51.path(root,era,s,a,b)
        marks=list(returns(prices,rates,a,b,bp))
        if not isclose(marks[-1][1]*float(r['size']),float(r['pnl']),abs_tol=1.e-6,rel_tol=0):
            raise ValueError('exit mismatch')
        yield dict(era=era,bp=bp,symbol=s,entry=a,**classify(marks))
    if len(seen)!=644:
        raise ValueError('incomplete sample')


def summarize(rows):
    groups=defaultdict(list)
    for r in rows:
        year=str(datetime.fromtimestamp(r['entry']/1000,timezone.utc).year)
        for period in (year,r['era'],'both'):
            groups[r['bp'],period].append(r)
    for (bp,period),group in sorted(groups.items()):
        active=[r for r in group if r['activation'] is not None]
        cont=[r for r in active if r['continuation']]
        pulls=[r for r in active if r['pullback'] is not None]
        later=[r for r in pulls if r['recovered']]
        yield dict(bp=bp,period=period,entries=len(group),active=len(active),
            continued=len(cont),not_continued=len(active)-len(cont),
            continuation_pct=round(100*len(cont)/len(active),5) if active else None,
            pullback_half_pct=len(pulls),recovered_above_first=len(later),
            pullback_final_positive=sum(r['final_pct']>0 for r in pulls),
            active_final_negative=sum(r['final_pct']<0 for r in active),
            median_min_to_activation=median((r['activation']-r['entry'])/60000 for r in active) if active else None)


def write(path,rows):
    with path.open('w',newline='') as f:
        out=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        out.writeheader()
        out.writerows(rows)


if __name__=='__main__':
    root,fixed,out=map(Path,sys.argv[1:])
    rows=list(details(root,fixed))
    write(out/'first_detail.csv',rows)
    write(out/'first121.csv',list(summarize(rows)))
