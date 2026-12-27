"""M20.101–105. Fixed entry cohort, no refit or annual resizing."""
import csv
from datetime import datetime, date, timezone
from hashlib import sha256
from itertools import combinations, permutations
from math import fsum, isclose, isfinite
from pathlib import Path
from statistics import mean
import sys

DIGEST = 'e4aa19d083c9bb1bc255cbcab2ea48122bc4944a2e7b20ffe46dc23c32e646b2'
YEARS = (2024,2025,2026)
FACTORS = ('entries','hit','win','nonwin')


def utc(t):
    return datetime.fromtimestamp(int(t)/1000,timezone.utc).date()


def span(year,sample):
    if year not in YEARS or sample not in ('available','feb_nov'):
        raise ValueError('outside study')
    if sample=='feb_nov':
        return date(year,2,1), date(year,11,30)
    return max(date(2024,1,29),date(year,1,1)),min(date(year,12,31),date(2026,11,30))


def read(source):
    raw=Path(source).read_bytes()
    if sha256(raw).hexdigest()!=DIGEST:
        raise ValueError('unexpected source')
    records=[]
    seen=set()
    for r in csv.DictReader(raw.decode().splitlines()):
        if r['era']!='OKX':
            continue
        d=utc(r['entry'])
        k=(r['bp'],r['symbol'],r['entry'])
        if k in seen or d.year!=int(r['year']) or not date(2024,1,29)<=d<=utc(r['last_exit'])<=date(2026,11,30):
            raise ValueError('entry date or duplicate')
        seen.add(k)
        x={s:float(r[s]) for s in ('size','gross','cost','funding','net')}
        if not (all(map(isfinite,x.values())) and x['size']>0 and x['cost']>=0
                and isclose(x['gross']-x['cost']+x['funding'],x['net'],abs_tol=1e-8)):
            raise ValueError('accounting')
        records.append(dict(bp=int(r['bp']),d=d,symbol=r['symbol'],**x))
    return records


def factors(values):
    pos=[v for v in values if v>0]
    neg=[v for v in values if v<=0]
    if not pos or not neg:
        raise ValueError('need wins and nonwins')
    return len(values),len(pos)/len(values),mean(pos),mean(neg)


def result(v):
    count,h,w,l=v
    return count*(h*w+(1-h)*l)


def decompose(a,b):
    # Average each replacement effect over all 4! orders.
    effects=[[] for _ in FACTORS]
    for order in permutations(range(4)):
        x=list(a)
        for i in order:
            previous=result(x)
            x[i]=b[i]
            effects[i].append(result(x)-previous)
    out=list(map(mean,effects))
    if not isclose(fsum(out),result(b)-result(a),abs_tol=1e-8):
        raise ValueError('bridge')
    return dict(zip(FACTORS,out))


def amounts(rows,unit):
    if unit not in ('actual','per100'):
        raise ValueError('unit')
    return [{k:r[k]*(100/r['size'] if unit=='per100' else 1)
             for k in ('gross','cost','funding','net')} for r in rows]


def summary(rows,unit):
    a=amounts(rows,unit)
    values=[r['net'] for r in a]
    wins=[v for v in values if v>0]
    losses=[v for v in values if v<0]
    top=fsum(sorted(wins,reverse=True)[:5])
    return dict(entries=len(values),wins=len(wins),losses=len(losses),
                hit_pct=100*len(wins)/len(values) if values else None,
                avg_win=mean(wins) if wins else None,avg_loss=mean(losses) if losses else None,
                **{k:fsum(r[k] for r in a) for k in ('gross','cost','funding','net')},
                avg_net=mean(values) if values else None,top5=top,ex5=fsum(values)-top)


def write(path,rows):
    with path.open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        writer.writeheader()
        for row in rows:
            writer.writerow({k:round(v,8) if isinstance(v,float) else v for k,v in row.items()})


def run(source,out):
    data=read(source)
    totals,effects,coins=[],[],[]
    for bp in (7,14):
        for sample in ('available','feb_nov'):
            for unit in ('actual','per100'):
                ids=dict(bp=bp,sample=sample,unit=unit)
                by_year={}
                for y in YEARS:
                    start,end=span(y,sample)
                    subset=[r for r in data if r['bp']==bp and start<=r['d']<=end]
                    totals.append(dict(**ids,year=y,start=start,end=end,**summary(subset,unit)))
                    by_year[y]=factors([r['net'] for r in amounts(subset,unit)])
                    for s in sorted({r['symbol'] for r in data}):
                        group=[r for r in subset if r['symbol']==s]
                        coins.append(dict(**ids,year=y,symbol=s,**summary(group,unit)))
                for a,b in combinations(YEARS,2):
                    left,right=by_year[a],by_year[b]
                    effects.append(dict(**ids,first=a,last=b,delta=result(right)-result(left),
                                        **decompose(left,right)))
    write(out/'annual.csv',totals)
    write(out/'annual_effects.csv',effects)
    write(out/'annual_coins.csv',coins)


if __name__=='__main__':
    run(sys.argv[1],Path(sys.argv[2]))
