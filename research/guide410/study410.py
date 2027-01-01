"""Offline paired comparisons. Run from guide410 with Python 3.12."""
import csv,sys
from contextlib import chdir
from math import fsum
from pathlib import Path
from collections import defaultdict
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'guide360'))
import study360 as old
from study360 import table,s


def load():
    with chdir(ROOT/'guide360'):
        return old.load()


def changed(t,rule):
    return bool(t['cut'] and rule in ('beide','Long' if t['side']==1 else 'Short'))


def pnl(t,rule,size,limit=None,stress=1):
    early=changed(t,rule)
    x=t['early' if early else 'exit']
    carry=t['carry' if early else 'funding']
    e=t['entry'] if limit is None else limit
    fee=stress*.0001*((11 if limit is None else 5)*e+11*x)
    return size*(t['side']*(x-e)+carry-fee)/e


def lf(rows):
    w=[r for r in rows if r['coin']=='WLD']
    groups=[('WLD',w,k) for k in ('Basis','Long','Short','beide')]
    for year in (2024,2025,2026):
        groups.extend((str(year),[r for r in w if r['year']==year],k) for k in ('Long','Short'))
    for c in ('LINK','DOT','Rest','Transfer'):
        if c=='Rest':
            g=[r for r in rows if r['coin'] not in ('WLD','LINK','DOT')]
        elif c=='Transfer':
            g=[r for r in rows if r['coin']!='WLD']
        else:
            g=[r for r in rows if r['coin']==c]
        groups.extend((c,g,k) for k in ('Long','Short'))
    groups.extend(('WLD-fix',w,k) for k in ('Long','Short'))
    for i,(tag,g,rule) in enumerate(groups,111):
        def calc(r,k,b=1):
            return pnl(r,k,100 if tag=='WLD-fix' else r['size'],stress=b)
        diff=[calc(r,rule)-calc(r,'Basis') for r in g if changed(r,rule)]
        values=[calc(r,rule) for r in g]
        yield [f'LF{i}',tag,rule,len(g),len(diff),sum(d>0 for d in diff),
               fsum(values),fsum(diff),fsum(diff)-max([0]+diff),
               fsum(values)-fsum(sorted(values,reverse=True)[:3]),fsum(calc(r,rule,2) for r in g)]


def fill(side,prior,opening,high,low):
    p=prior*(1-side*.0002)
    if side*(opening-p)>0 and side*((low if side==1 else high)-p)<0:
        return p
    return None


def sim(rows,quotes,rule,passive,dynamic=True):
    active=[]
    entries=[]
    blocked=miss=0
    peak=0
    for t in sorted(rows,key=lambda a:(a['start'],('WLD','LINK','DOT').index(a['coin']))):
        start=t['start']
        active=[x for x in active if x[0]>start]
        size=t['size'] if dynamic else 100.
        used=fsum(x[1] for x in active)
        if used+size>200 or any(c==t['coin'] for _,_,c in active):
            blocked+=1
            continue
        peak=max(peak,used+size)
        limit=None
        if passive:
            prior,o,h,l,v=quotes[t['coin'],start]
            assert o==t['entry']
            limit=fill(t['side'],prior,o,h,l) if v>0 else None
            if limit is None:
                miss+=1
                active.append((start+60,size,t['coin']))
                continue
        end=t['cut'] if changed(t,rule) else t['end']
        active.append((end,size,t['coin']))
        if passive and ((h>=1.06*o) if t["side"]==1 else (l<=.94*o)):
            assert end==start+1800 and t["side"]*(t["exit"]-o)>0
            entries.append((end,-.0016*size,-.0032*size))
            continue
        entries.append((end,pnl(t,rule,size,limit),pnl(t,rule,size,limit,2)))
    assert peak<=200 and len(entries)+blocked+miss==len(rows)
    times=defaultdict(float)
    for end,v,_ in entries:
        times[end]+=v
    equity=top=1000.
    dd=0.
    for end in sorted(times):
        equity+=times[end]
        top=max(top,equity)
        dd=max(dd,top-equity)
    return [len(entries),miss,blocked,peak,equity,dd,
            equity-fsum(sorted((v for _,v,_ in entries),reverse=True)[:3]),
            1000+fsum(v for _,_,v in entries)]


def pf(rows):
    quotes={(r['coin'],int(r['start'])):tuple(float(r[x]) for x in ('prior','o','h','l','v'))
            for r in s.read('quotes.csv')}
    for j,coins in enumerate([('WLD',),('WLD','LINK','DOT')]):
        group=[r for r in rows if r['coin'] in coins]
        for i,(name,rule,maker,vol) in enumerate([
            ('Fix','Basis',False,False),('Vol','Basis',False,True),
            ('Vol','Long',False,True),('Maker','Basis',True,True),('Maker','Long',True,True)]):
            yield [f'PF{101+j*5+i}',len(coins),name,rule,*sim(group,quotes,rule,maker,vol)]


def gt():
    rows=s.read('trend.csv')
    for j,tag in enumerate(('Alt','Transfer')):
        panel=[r for r in rows if r['panel']==tag]
        groups=[('alle',k,panel) for k in ('base','screen','replay')]
        groups.extend((str(y),'replay',[r for r in panel if int(r['year'])==y])
                      for y in (2024,2025,2026))
        groups.extend((name,'replay',[r for r in panel if int(r['side'])==d])
                      for name,d in [('Long',1),('Short',-1)])
        groups.extend([(name,'replay',[r for r in panel if bool(int(r['base']))==orig])
                       for name,orig in [('Original',True),('Neu',False)]])
        for i,(label,key,g) in enumerate(groups):
            sub=[r for r in g if int(r[key])]
            n=len(sub)
            fast=sum(int(r['fast']) for r in sub)
            values=[float(r['net']) for r in sub]
            yield [f'GT{151+j*10+i}',tag,label,key,n,fast,100*fast/n if n else 0,
                   fsum(values),fsum(float(r['stress']) for r in sub),
                   fsum(sorted(values)[:-10]),fsum(values)-fsum(float(r['net']) for r in g if int(r['base']))]


if __name__=='__main__':
    rows=load()
    print('# Guide410 · Einzelergebnisse')
    table('Ausstiege in USDT','ID Gruppe Regel N geändert besser Netto Δ Δex1 ex3 2×',lf(rows))
    table('Ausführung in USDT','ID Coins Einstieg Alarm N verpasst blockiert Spitze Ende DD ex3 Ende2×',pf(rows))
    table('Trend in R','ID Gruppe Teil Modus N früh Quote% Netto 2× ex10 ΔBasis',gt())
