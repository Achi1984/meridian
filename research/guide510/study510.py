"""Offline pre-specified comparisons for Guide510."""
from math import fsum
from collections import defaultdict
from statistics import pstdev
from prepare510 import inputs,stamp,ROOT,read
from study410 import table,pnl,load

def gt():
    rows=read('shorts.csv')
    for j,p in enumerate(('Alt','Transfer')):
        g=[r for r in rows if r['panel']==p]
        groups=[('Alle',g),('RSI<30',[r for r in g if float(r['rsi'])<30]),
                ('RSI≥30',[r for r in g if float(r['rsi'])>=30]),
                ('Fall≥2',[r for r in g if float(r['drop'])>=2]),
                ('Fall<2',[r for r in g if float(r['drop'])<2])]
        groups.extend((label,[r for r in g if r['pressure']==k])
                      for label,k in [('Druck','1'),('Ohne','0'),('Fehlt','-1')])
        groups.extend([('Beide',[r for r in groups[1][1] if float(r['drop'])>=2]),
                       ('RSI+Druck',[r for r in groups[1][1] if r['pressure']=='1'])])
        for i,(tag,group) in enumerate(groups):
            v=[float(r['net']) for r in group]
            fast=sum(int(r['fast']) for r in group)
            yield [f'GT{191+j*10+i}',p,tag,len(v),fast,100*fast/len(v) if v else '-',
                   sum(x>0 for x in v),fsum(v),fsum(float(r['stress']) for r in group),
                   fsum(sorted(v)[:-3]) if len(v)>3 else '-']


def lf(rows):
    x={int(r['start']):r for r in read('exits.csv')}
    for j,y in enumerate((0,2024,2025,2026)):
        g=[r for r in rows if r['name']=='WLD' and (not y or r['year']==y)]
        for i,k in enumerate(('base','flat','lock','next','flat')):
            v=[]
            diff=[]
            stress=[]
            fees=[]
            for r in g:
                limit=r['limit'] if i==4 else None
                if i==4 and limit is None:
                    continue
                a=x[r['start']]
                t=r if i==0 else dict(r,exit=float(a[k]),funding=float(a['f'+k]))
                def calc(row,b=1):
                    return pnl(row,'Basis',r['size'],limit,b)
                v.append(calc(t))
                stress.append(calc(t,2))
                fees.append(calc(t,0)-v[-1])
                if t['exit']!=r['exit'] or t['funding']!=r['funding']:
                    diff.append(v[-1]-calc(r))
            yield [f'LF{151+5*j+i}',y or 'alle','maker' if i==4 else k,len(v),len(diff),
                   sum(d>0 for d in diff),fsum(diff),fsum(v),fsum(stress),fsum(sorted(v)[:-3]),
                   1+fsum(v)/fsum(fees)]


def lanes(rows):
    streams=defaultdict(list)
    for r in rows:
        streams[r['name']].append(r)
    streams['ETH']=[r for r in load() if r['coin']=='ETH']
    for r in read('btc.csv'):
        streams['BTC'].append(dict(cut=0,**{k:int(r[k]) for k in ('start','end','side')},
                                    **{k:float(r[k]) for k in ('entry','exit','funding')}))
    return streams


def year(g,y):
    return [r for r in g if stamp(y)<=r['start']<stamp(y,12)]


def scale(streams,y):
    d={}
    for k,g in streams.items():
        daily=[0.]*((stamp(y,12)-stamp(y))//86400)
        for r in year(g,y):
            assert r['end']<=stamp(y,12)
            daily[(r['end']-1-stamp(y))//86400]+=pnl(r,'Basis',100)
        d[k]=pstdev(daily)
    assert min(d.values())>0
    return {k:100*min(d.values())/v for k,v in d.items()},d


def account(streams,group,y,weights):
    events=defaultdict(float)
    trade=[]
    for k in group:
        amount=weights[k]/len(group)
        assert 0<amount<=100/len(group)
        last=0
        for r in year(streams[k],y):
            assert last<=r['start']<r['end']<=stamp(y,12)
            last=r['end']
            v=pnl(r,'Basis',amount)
            events[last]+=v
            trade.append((v,pnl(r,'Basis',amount,stress=2)))
    peak=balance=1000.
    dd=0.
    for t in sorted(events):
        balance+=events[t]
        peak=max(peak,balance)
        dd=max(dd,peak-balance)
    return len(trade),balance-1000,dd,fsum(x[1] for x in trade),fsum(sorted(x[0] for x in trade)[:-3])


def pf(rows):
    streams=lanes(rows)
    names=['WLD','A120','A240','BTC','ETH']
    groups=[[k] for k in names]+[['WLD',k] for k in names[1:]]+[['WLD','BTC','A120']]
    scales=[scale(streams,y)[0] for y in (2024,2025)]
    for i,group in enumerate(groups):
        a,b=[account(streams,group,y,w) for y,w in zip((2025,2026),scales)]
        yield [f'PF{121+i}','+'.join(group),a[0],a[1],a[2],b[0],b[1],b[2],a[1]+b[1],a[3]+b[3],a[4]+b[4]]


if __name__=='__main__':
    rows=inputs()
    print('# Guide510 · Einzelprüfungen')
    table('Neue Shorts bei fallendem BTC in R','ID Gruppe Teil N Früh Quote% Gewinner Netto 2× ex3',gt())
    table('WLD in USDT','ID Jahr Regel N Geändert Besser ΔExit Netto 2× ex3 Kostengrenze',lf(rows))
    table('Portfolio in USDT','ID Gruppe N25 Netto25 DD25 N26 Netto26 DD26 Summe 2× ex3proJahr',pf(rows))
    streams=lanes(rows)
    table('Nominale vor Aufteilung in USDT','Testjahr WLD A120 A240 BTC ETH',
          [[y,*[scale(streams,y-1)[0][k] for k in ('WLD','A120','A240','BTC','ETH')]] for y in (2025,2026)])
