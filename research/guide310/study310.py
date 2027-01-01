"""Replays Guide260, never accesses accounts or places orders."""
import json,sys,csv
from collections import defaultdict
from datetime import datetime,timezone
from math import fsum,isclose
from pathlib import Path
from statistics import mean

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'guide260'))
import study260 as s
from study import table

YEARS=(2024,2025,2026)


def fixed(rows):
    selected=[]
    for year in YEARS:
        g=[r for r in rows if r['year']==year]
        trace=[]
        sim=s.sim(g,{},11,'Fix',trace)
        idx={(r['start'],r['name'],r['coin']):r for r in g}
        assert len(idx)==len(g)
        chosen=[idx[t,name,c] for name,_,_,t,c in trace]
        assert isclose(sum(100*s.ret(r,11) for r in chosen),sim[6]-1000)
        selected.extend(chosen)
    return selected


def gt(rows):
    selected=fixed(rows)
    g=[r for r in selected if r['year']==2025]
    trends=[r for r in g if r['name']=='Trend']
    groups=[(str(y),[r for r in selected if r['year']==y]) for y in YEARS]
    groups.extend((k,[r for r in g if r['name']==k]) for k in ('A120','A240','WLD','Trend'))
    groups.extend((k,[r for r in trends if r['side']==side]) for k,side in [('TrendLong',1),('TrendShort',-1)])
    groups.extend((k,[r for r in trends if r['state']==state]) for k,state in [('BTC↓',-1),('BTC=',0),('BTC↑',1)])
    groups.extend((k,[r for r in trends if r['fast']==fast]) for k,fast in [('früh',True),('Rest',False)])
    groups.extend((f'Q{q+1}',[r for r in g if (datetime.fromtimestamp(r['start'],timezone.utc).month-1)//3==q]) for q in range(4))
    groups.extend((k,[r for r in g if (s.ret(r,11)>0)==win]) for k,win in [('Gewinner',True),('Verlierer',False)])
    for i,(tag,part) in enumerate(groups,111):
        price=fsum(100*r['side']*(r['exit']-r['entry'])/r['entry'] for r in part)
        carry=fsum(100*r['funding']/r['entry'] for r in part)
        costs=-fsum(.11*(1+r['exit']/r['entry']) for r in part)
        values=sorted([100*s.ret(r,11) for r in part],reverse=True)
        net=fsum(values)
        assert abs(price+carry+costs-net)<1e-8
        yield [f'GT{i}',tag,len(part),price,carry,costs,net,net+costs,
               *(net-fsum(x for x in values[:k] if x>0) for k in (1,3,10))]


def first(r,events):
    hits=[(t//1800+1)*1800 for t,side in events
          if r['start']<t<r['end'] and side==-r['side']]
    return min((t for t in hits if t<r['end']),default=None)


def events():
    out=defaultdict(list)
    for r in s.read(ROOT/'guide50/windows.csv'):
        if r['cluster']==r['fall']=='1' and r['day'][5:7]!='12':
            out['BTC'].append((int(r['ts'])+900,int(r['side'])))
    for k,d,h,x,flags in json.loads(Path('archives.json').read_text()):
        if k not in ('BTC','missing'):
            out[k].extend((t,side) for t,side in flags if side)
    return out


def affected(rows,alerts,source):
    for r in rows:
        key=r['coin']+'USDT' if source=='Coin' else source
        t=first(r,alerts[key])
        if t:
            yield r,t


def lf(rows):
    alerts=events()
    prices={(r['coin'],int(r['t'])):(float(r['open']),float(r['fund']))
            for r in s.read('prices.csv')}
    for i,source in enumerate(('BTC','Coin','proxy')):
        for j,tag in enumerate(('alle','A120','A240','WLD','2025')):
            g=[r for r in rows if tag in ('alle',r['name'],str(r['year']))]
            change=[]
            stressed=[]
            days=set()
            for r,t in affected(g,alerts,source):
                px,carry=prices[r['coin'],t]
                start_carry=prices[r['coin'],r['start']][1]
                early=dict(r,exit=px,funding=-r['side']*(carry-start_carry))
                for bp,v in ((11,change),(22,stressed)):
                    v.append(100*(s.ret(early,bp)-s.ret(r,bp)))
                days.add(t//86400)
            yield [f'LF{76+5*i+j}',source,tag,len(g),len(change),len(days),
                   sum(v>0 for v in change),fsum(change),fsum(stressed),
                   fsum(change)-max([0]+change)]


def legs(rows,mode,bp,weight_bp=11):
    history=defaultdict(list)
    pending=iter(sorted(rows,key=lambda r:r['end']))
    nxt=next(pending,None)
    for r in rows:
        while nxt and nxt['end']<r['start']:
            history[nxt['name']].append(s.ret(nxt,weight_bp))
            nxt=next(pending,None)
        if mode in ('A120','WLD') and mode!=r['name']:
            continue
        size=50. if mode=='2:1' and r['name']=='WLD' else 100.
        if mode=='Kelly':
            size=1000*s.fraction(history[r['name']])
        if size>0:
            yield size,s.ret(r,bp),(r['end']-r['start'])/3600


def scaled(items,budget):
    total=fsum(a for a,r in items)
    if not 0<=budget<=total:
        raise ValueError('budget')
    return fsum(a*r for a,r in items)*budget/total if total else 0.


def pf(rows):
    modes=['A120','WLD','1:1','2:1','Kelly']
    for i,y in enumerate(YEARS):
        g=[r for r in rows if r['year']==y and r['name'] in ('A120','WLD')]
        results={(k,b):list(legs(g,k,b)) for k in modes for b in (11,22)}
        total=lambda a:fsum(w for w,x,h in a)
        budget=min(total(a) for a in results.values())
        hours=min(fsum(w*h for w,x,h in a) for a in results.values())
        assert budget>0 and hours>0
        for j,k in enumerate(modes):
            a=results[k,11]
            b=results[k,22]
            def match(items):
                return scaled([(w,x) for w,x,h in items],budget)
            raw=fsum(w*x for w,x,h in a)
            exposure=fsum(w*h for w,x,h in a)
            winners=sorted((w*x for w,x,h in a if x>0),reverse=True)
            stress=list(legs(g,k,22,22))
            yield [f'PF{76+i*5+j}',y,k,len(a),total(a),raw,budget,match(a),match(b),
                   (raw-fsum(winners[:3]))*budget/total(a) if total(a) else 0,
                   hours,raw*hours/exposure if exposure else 0,len(stress),fsum(w*x for w,x,h in stress)]


def inputs():
    from contextlib import chdir
    with chdir(ROOT/'guide260'):
        return s.signals(s.panels()[0])


if __name__=='__main__':
    rows=inputs()
    print('# Guide310 · Einzelprüfungen in USDT')
    table('Fixe Ausführung, ab GT114 nur 2025','ID Teil N Kurs Funding Kosten Netto 2× ex1 ex3 ex10',gt(rows))
    table('Ausstieg nach Warnung, 100 USDT je Signal','ID Quelle Teil N Ausstiege Tage besser Δ Δ2× ex1',
          lf([r for r in rows if r['name']!='Trend']))
    table('Kapitalvergleich','ID Jahr Regel N Summe Roh Budget Gleich Gleich2× ex3 Stundenbudget Zeitgleich Nneu Roh2×neu',pf(rows))
