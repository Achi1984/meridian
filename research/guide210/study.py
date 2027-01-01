"""Guide210. Fixed historical transfer and portfolio diagnostics, no trading."""
import csv
from collections import defaultdict
from decimal import Decimal
from math import fsum
from random import Random
from statistics import mean


def read(name):
    with open(name+'.csv') as f:
        return list(csv.DictReader(f))


def load():
    rows=read('trend')
    for j,r in enumerate(rows):
        for k in ('year','start','end','side'):
            r[k]=int(r[k])
        for k in ('base','stress'):
            r[k]=float(r[k])
        down=Decimal(r['now'])*100<Decimal(r['prior'])*98
        keep=not down or 2*float(r['distance'])>=float(r['atr'])
        r.update(idx=j,down=down,keep=keep,week=(r['start']//86400+3)//7)
    assert len(rows)==1449 and len({(r['start'],r['coin']) for r in rows})==1449
    return rows


def control(rows):
    cells=defaultdict(list)
    for r in rows:
        cells[r['week'],r['side']].append(r)
    return fsum(mean(r['base'] for r in g)*sum(r['keep'] for r in g) for g in cells.values())


def summary(rows):
    kept=[r for r in rows if r['keep']]
    net=fsum(r['base'] for r in kept)
    original=fsum(r['base'] for r in rows)
    down=[r for r in rows if r['down']]
    diff=fsum(r['base'] for r in down if r['keep'])-control(down)
    return [len(rows),len(kept),original,net,net-original,
            -fsum(r['stress'] for r in rows if not r['keep']),diff]


def gt(rows):
    yield ['GT71','Gesamt',*summary(rows)]
    for i,year in enumerate(range(2022,2027),72):
        yield [f'GT{i}',year,*summary([r for r in rows if r['year']==year])]
    for i,c in enumerate(sorted(set(r['coin'] for r in rows)),77):
        yield [f'GT{i}',c,*summary([r for r in rows if r['coin']==c])]
    for i,(tag,g) in enumerate([('früher',[r for r in rows if r['year']<2024]),
                               ('parallel',[r for r in rows if r['year']>=2024]),
                               ('BTC↓',[r for r in rows if r['down']])],87):
        yield [f'GT{i}',tag,*summary(g)]
    gains=defaultdict(float)
    for r in rows:
        gains[r['coin']]-=r['base']*(not r['keep'])
    best=max(gains,key=gains.get)
    yield ['GT90','ohne '+best,*summary([r for r in rows if r['coin']!=best])]


def blocks(rows):
    weeks=defaultdict(float)
    for r in rows:
        weeks[r['week']]-=r['base']*(not r['keep'])
    values=[weeks[w] for w in range(min(weeks),max(weeks)+1)]
    rng=Random(3650)
    sims=sorted(fsum(rng.choices(values,k=len(values))) for _ in range(5000))
    return len(values),sum(v>0 for v in values),sum(v<0 for v in values),sims[124],sims[4874]


def lf():
    events=read('events')
    for i,(tag,group) in enumerate([
        ('alle',events),('groß',[r for r in events if float(r['usd'])>=1e6]),
        ('kleiner',[r for r in events if float(r['usd'])<1e6]),
        ('Kauf',[r for r in events if int(r['side'])==1]),
        ('Verkauf',[r for r in events if int(r['side'])==-1])]):
        for j,bp in enumerate((5,11,22)):
            def net(r,k):
                ratio=float(r[k])
                return int(r['side'])*(ratio-1)*10000-bp*(1+ratio)
            a,b=([net(r,k) for r in group] for k in ('short','long'))
            days=defaultdict(list)
            for r,x,y in zip(group,a,b):
                days[int(r['ts'])//86400].append(y-x)
            yield [f'LF{46+3*i+j}',tag,bp,len(a),len(days),mean(a),mean(b),mean(b)-mean(a),
                   mean(mean(v) for v in days.values())]


def size(mode,values):
    if mode=='parallel' and values:
        return .5
    if mode in ('rho','rhoBasis') and any(v is None or v>=.6 for v in values):
        return .5
    return 1.


def portfolio(rows,pairs,mode):
    active=[]
    pnl=defaultdict(float)
    stress=0.
    n=cuts=missing=high=0
    units=0.
    for r in rows:
        if mode not in ('Basis','rhoBasis') and not r['keep']:
            continue
        active=[a for a in active if a['end']>r['start']]
        if len(active)>=3:
            continue
        assert all(t['coin']!=r['coin'] for t in active)
        values=[pairs[r['idx'],a['idx']] for a in active]
        w=size(mode,values)
        high+=any(v is not None and v>=.6 for v in values)
        missing+=None in values
        active.append(r)
        cuts+=w<1
        n+=1
        units+=w
        pnl[r['end']]+=w*r['base']
        stress+=w*r['stress']
    peak=dd=eq=0.
    for t in sorted(pnl):
        eq+=pnl[t]
        peak=max(peak,eq)
        dd=max(dd,peak-eq)
    return [n,cuts,missing,high,units,eq,stress,dd,eq/units]


def pf(rows):
    pairs={(int(r['new']),int(r['old'])):float(r['rho']) if r['rho'] else None
           for r in read('pairs')}
    for i,(tag,g) in enumerate([('alle',rows),('2022–23',[r for r in rows if r['year']<2024]),
                               ('2024–26',[r for r in rows if r['year']>=2024])]):
        for j,k in enumerate(('Basis','Filter','parallel','rho','rhoBasis')):
            yield [f'PF{46+5*i+j}',tag,k,*portfolio(g,pairs,k)]


def table(title,header,rows):
    print('\n## '+title+'\n')
    print('| '+' | '.join(header.split())+' |')
    print('|'+'---|'*len(header.split()))
    for r in rows:
        assert len(r)==len(header.split())
        print('| '+' | '.join(f'{x:.3f}' if isinstance(x,float) else str(x) for x in r)+' |')


if __name__=='__main__':
    rows=load()
    print('# Guide210 · Ergebnisse')
    table('Trend in R','ID Teil N behalten Basis Filter Δ Δ2× ΔZufall',gt(rows))
    print('\nWochen gesamt / besser / schlechter / 95-%-Bereich für Δ in R',
          ' / '.join(str(round(x,3)) for x in blocks(rows)))
    table('Liquidationen in bp','ID Teil bp N Tage 35min 95min Δ ΔTag',lf())
    table('Portfolio in R','ID Teil Modus N halbiert Lücke hoch Einheiten Netto 2× DD R/Einheit',pf(rows))
