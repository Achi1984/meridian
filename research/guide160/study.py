"""Exploratory paired comparisons. Run from guide160 with Python 3.12."""
import csv
import hashlib
import sys
from collections import defaultdict
from itertools import groupby
from math import fsum
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'guide110'))
from confirm import data
from pf110 import Capital, History, weights, sources, replay, END, TEST, WINDOWS


def weight(state, dist):
    return (0., .5) if state == -1 and not dist else (1., 1.)


def outcome(t, rule, stress=False):
    x = t['stress' if stress else 'base']
    if t['state'] != -1 or rule == 'base':
        return x
    if rule == 'wait':
        return t['wait2' if stress else 'wait']
    if rule == 'volume':
        return x if t['vol'] else None
    w = weight(t['state'], t['dist'])[('hard', 'half').index(rule)]
    return w*x if w else None


def trend():
    rows = data()
    down = [r for r in rows if r['state']==-1]
    assert len(rows)==1990 and len(down)==797
    panels = [(p,k,rows if p=='alle' else down) for p in ('alle','BTC↓')
              for k in ('base','hard','half','volume','wait')]
    for key, values in [('side',(-1,1)),('year',(2024,2025,2026))]:
        for v in values:
            panels.append((str(v),'hard',[r for r in down if r[key]==v]))
    panels += [('andere','hard',[t for t in rows if t['state']!=-1]),
               ('früh','hard',[t for t in down if t['fast']]),
               ('übrige','hard',[t for t in down if not t['fast']]),
               ('Gewinner','hard',[t for t in down if t['base']>0]),
               ('Verlierer','hard',[t for t in down if t['base']<=0])]
    for i,(tag,k,group) in enumerate(panels,51):
        weekly = defaultdict(float)
        pnl = []
        stress = []
        for t in group:
            y = outcome(t,k)
            weekly[(t['day']+3)//7] += (y or 0)-t['base']
            if y is not None:
                pnl.append(y)
                stress.append(outcome(t,k,True))
        yield [f'GT{i}',tag,k,len(group),len(pnl),sum(t['base'] for t in group),
               fsum(pnl),fsum(stress),fsum(sorted(pnl)[:-10]),
               sum(x>0 for x in weekly.values()),sum(x<0 for x in weekly.values()),
               fsum(weekly.values())-max(0,max(weekly.values()))]


def liquid():
    path = ROOT/'guide50/windows.csv'
    if hashlib.sha256(path.read_bytes()).hexdigest() != 'd268fe0efd894cd132a6fe05a5521feb9a46a34bcc185a0d7c28388a2f80aeef':
        raise ValueError('windows changed')
    with path.open() as f:
        rows = [r for r in csv.DictReader(f) if int(r['n'])>0]
    groups = [('Cluster OI↓',1,1),('Cluster Rest',1,0),('einzeln OI↓',0,1),
              ('einzeln Rest',0,0),('gesamt',None,None)]
    i=31
    for tag,c,o in groups:
        for side in (0,1,-1):
            xs = [r for r in rows if (not side or int(r['side'])==side)
                  and (c is None or (int(r['cluster']),int(r['fall']))==(c,o))]
            days = defaultdict(list)
            for r in xs:
                days[r['day']].append(float(r['lag11']))
            daily = sorted(mean(v) for v in days.values())
            yield [f'LF{i}',tag,side,len(xs),len(days),
                   *(mean(float(r[key]) for r in xs) for key in
                     ('lag0','lag11','lag22','lagrev11','lagrev22','all11')),
                   mean(daily),mean(daily[:-1])]
            i+=1


def scale(last, occupied):
    loss = .5 if last is not None and last<0 else 1.
    overlap = .5 if occupied else 1.
    return (1.,loss,overlap,loss*overlap)


def portfolio(legs, slots, mode):
    rows = [r for r in legs if any(a<=r[0]<b for a,b in WINDOWS)]
    history = History(rows)
    cap = Capital()
    active, results = [], []
    last = None
    reduced = 0
    sizes = []

    def settle(before):
        nonlocal last
        while active and min(x[0] for x in active)<before:
            when = min(x[0] for x in active)
            group = [x[1] for x in active if x[0]==when]
            active[:] = [x for x in active if x[0]!=when]
            last = fsum(group)
            cap.book(when,last)
            results.extend(group)

    for t,batch in groupby(sorted(rows,key=lambda x:x[0]),key=lambda x:x[0]):
        if t<TEST:
            continue
        settle(t)
        history.before(t)
        if len(active)>=slots or cap.halted(t):
            continue
        locked = set().union(*(b[2] for b in active))
        basket = weights(list(batch),locked,history,True)
        if not basket:
            continue
        factor = scale(last,len(active))[mode]
        size = 30/slots*factor
        reduced += int(factor<1)
        sizes.append(size)
        assert not locked.intersection(r[3] for r,w in basket)
        assert size+sum(b[3] for b in active)<=30
        active.append((max(r[1] for r,w in basket),size*fsum(r[4]*w/3 for r,w in basket),
                       {r[3] for r,w in basket},size))
    settle(END+1)
    assert not active
    return [len(results),reduced,mean(sizes),cap.nav,100*cap.dd,
            cap.nav-fsum(sorted(results)[-3:])]


def risk():
    i=31
    for bp in (11,22):
        legs = list(sources(bp))
        for slots in (1,3):
            for mode,name in enumerate(('Basis','Verlust','Parallel','beide')):
                if slots==1 and mode>1:
                    continue
                result = portfolio(legs,slots,mode)
                if mode==0:
                    ref = replay(legs,slots,True,True)
                    assert abs(result[3]-ref['nav'])<1e-8
                yield [f'PF{i}',bp,slots,name,*result]
                i+=1
    # Matched changes in account outcomes at 22 bp relative to 3-slot baseline.
    base = portfolio(legs,3,0)
    for mode,name in enumerate(('Verlust','Parallel','beide'),1):
        yield [f'PF{i}',22,3,'Δ '+name,*[a-b for a,b in zip(portfolio(legs,3,mode),base)]]
        i+=1


def table(title, header, rows):
    print('\n## '+title+'\n')
    print('| '+' | '.join(header.split())+' |')
    print('|'+'---|'*len(header.split()))
    for r in rows:
        assert len(r)==len(header.split())
        print('| '+' | '.join(f'{x:.3f}' if isinstance(x,float) else str(x) for x in r)+' |')


if __name__=='__main__':
    print('# Guide160 · Einzelergebnisse')
    table('Trend in R','ID Gruppe Regel N behalten Original Netto 2× exTop10 Wochen+ Wochen− ΔexBestwoche',trend())
    table('Liquidationen in bp','ID Gruppe Seite N Tage brutto netto 2× Umkehr Umkehr2× alle19 Tag exBesttag',liquid())
    table('Portfolio in USDT','ID bp Plätze Regel N gekürzt ØNominal Ende DD% exTop3',risk())
