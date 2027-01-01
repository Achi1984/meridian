"""Offline-only Guide460. Python 3.12 from this directory."""
import sys
from decimal import Decimal
from math import fsum,isclose
from collections import defaultdict
from prepare460 import read,ROOT
sys.path.insert(0,str(ROOT/'guide410'))
from study410 import load,fill,pnl,changed,table

def state(a,b):
    if not a or not b:
        return None
    d=100*Decimal(b)
    return int(d>102*Decimal(a))-int(d<98*Decimal(a))

def gt():
    phases={int(r['start']):state(r['prior'],r['current']) for r in read('btc.csv')}
    for j,p in enumerate(('Alt','Transfer')):
        allrows=[r for r in read(ROOT/'guide410/trend.csv') if r['panel']==p and r['replay']=='1']
        new=[r for r in allrows if r['base']=='0']
        for r in new:
            r['btc']=phases[int(r['start'])]
        down=[r for r in new if r['btc']==-1 and r['side']=='1']
        up=[r for r in new if r['btc']==1 and r['side']=='-1']
        groups=[('Replay',allrows),('Neu',new),('Ab', [r for r in new if r['btc']==-1]),
                ('AbLong',down),('AbShort',[r for r in new if r['btc']==-1 and r['side']=='-1']),
                ('Seitwärts',[r for r in new if r['btc']==0]),('Auf',[r for r in new if r['btc']==1]),
                ('AufShort',up),('VetoLong',[r for r in allrows if r not in down]),
                ('VetoBeide',[r for r in allrows if r not in down+up])]
        assert all(r['btc'] is not None for r in new)
        for i,(label,g) in enumerate(groups):
            v=[float(r['net']) for r in g]
            fast=sum(int(r['fast']) for r in g)
            yield [f'GT{171+10*j+i}',p,label,len(g),fast,100*fast/len(g) if g else '-',
                   sum(x>0 for x in v),fsum(v),fsum(float(r['stress']) for r in g),fsum(sorted(v)[:-3])]

def inputs():
    ctx={(r['coin'],int(r['start'])):r for r in read('context.csv')}
    quotes={int(r['start']):r for r in read(ROOT/'guide410/quotes.csv') if r['coin']=='WLD'}
    rows=[dict(r,name='WLD') for r in load() if r['coin']=='WLD']
    for r in read(ROOT/'guide260/entries.csv'):
        if r['name']!='WLD':
            rows.append(dict(coin='ALGO',cut=0,side=int(r['side']),name=r['name'],
                             start=int(r['start']),end=int(r['end']),entry=float(r['entry']),
                             exit=float(r['exit']),funding=float(r['funding'])))
    for r in rows:
        t=r['start']
        c=ctx[r['coin'],t]
        sigma=float(c['sigma'])
        size=min(100,.5/sigma) if sigma else 100
        assert isclose(r.get('size',size),size)
        r.update(size=size,rising=float(c['new'])>float(c['old']))
        q=quotes[t] if r['coin']=='WLD' else c
        prior,o,h,l,v=[float(q[k]) for k in ('prior','o','h','l','v')]
        assert o==r['entry'] and v>0 and prior==float(c['prior'])
        r['limit']=fill(r['side'],prior,o,h,l)
        if r['coin']=='WLD' and r['limit'] is not None:
            assert h<1.06*o if r['side']==1 else l>.94*o
    return sorted(rows,key=lambda r:r['start'])

def risk(r,half):
    return r['size']*(.5 if half and r['rising'] else 1)

def lf(rows):
    for j,y in enumerate((0,2024,2025,2026)):
        g=[r for r in rows if r['coin']=='WLD' and (not y or r['year']==y)]
        for i,rule in enumerate(('Basis','Basis','Long','Short','beide')):
            def value(r,k,b=1):
                return pnl(r,k,risk(r,i>0),stress=b)
            v=[value(r,rule) for r in g]
            diff=[value(r,rule)-value(r,'Basis') for r in g if changed(r,rule)]
            yield [f'LF{131+5*j+i}',y or 'alle','Halb' if i else 'Vol',rule,len(g),
                   sum(r['rising'] for r in g) if i else 0,len(diff),sum(x>0 for x in diff),
                   fsum(v),fsum(diff),fsum(diff)-max([0]+diff),fsum(sorted(v)[:-3]),
                   fsum(value(r,rule,2) for r in g)]

def simulate(g,mode):
    events=defaultdict(float)
    closed=[]
    ends={}
    missed=maker=0
    for r in g:
        coin=r['coin']
        assert r['start']>=ends.get(coin,0)
        size=100 if mode=='Fix' else risk(r,mode=='Halb')
        limit=None
        if mode=='Passiv' or (mode in ('Adaptiv','Halb') and not r['rising']):
            limit=r['limit']
            if limit is None:
                missed+=1
                continue
            maker+=1
        ends[coin]=r['end']
        net=pnl(r,'Basis',size,limit)
        events[r['end']]+=net
        closed.append((coin,size,net,pnl(r,'Basis',size,limit,2)))
    equity=top=1000
    dd=0
    for t in sorted(events):
        equity+=events[t]
        top=max(top,equity)
        dd=max(dd,top-equity)
    return [len(closed),maker,missed,fsum(x[1] for x in closed),
            *[fsum(x[2] for x in closed if x[0]==c) for c in ('ALGO','WLD')],
            equity,dd,equity-fsum(sorted(x[2] for x in closed)[-3:]),1000+fsum(x[3] for x in closed)]

def pf(rows):
    for j,algo in enumerate(('A120','A240')):
        g=[r for r in rows if r['name'] in (algo,'WLD')]
        for i,k in enumerate(('Fix','Vol','Passiv','Adaptiv','Halb')):
            yield [f'PF{111+5*j+i}',algo,k,*simulate(g,k)]

if __name__=='__main__':
    rows=inputs()
    print('# Guide460 · Einzelprüfungen')
    table('Folgeeinstiege in R','ID Gruppe Teil N Früh Quote% Gewinner Netto 2× ex3',gt())
    table('WLD in USDT','ID Jahr Größe Alarm N Halbiert Früher Besser Netto ΔAlarm Δex1 ex3 2×',lf(rows))
    table('Konto in USDT','ID ALGO Modus N Maker Verpasst Nominal ALGO-Netto WLD-Netto Ende DD ex3 Ende2×',pf(rows))
