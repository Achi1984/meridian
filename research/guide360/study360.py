"""Fixed screens and paired exit comparisons, offline."""
from collections import defaultdict
from contextlib import chdir
from decimal import Decimal
from math import fsum
from statistics import mean
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'guide310'))
from study310 import s,table
from fetch360 import COINS


def flags(side,o,h,l,c):
    o,h,l,c=map(lambda v:Decimal(str(v)),(o,h,l,c))
    span=h-l
    assert span>0 and side in (-1,1) and l<=min(o,c)<=max(o,c)<=h
    return 4*(h-c if side==1 else c-l)>span,2*abs(o-c)<span


def panels():
    with chdir(ROOT/'guide260'):
        dev,extra=s.panels()
    feats={(r['coin'],int(r['start'])):r for r in s.read('features.csv')}
    for panel in [dev,extra]:
        times=defaultdict(list)
        for t in sorted(panel,key=lambda r:r['start']):
            a=feats.pop((t['coin'],t['start']))
            d=t['side']
            args=(d,*(float(a[k]) for k in ('o','h','l','c')))
            weak,body=flags(*args)
            if 'args' in t:
                atr=t['args'][3]
                small=not t['dist']
                against=t['state']*d<0
                assert float(a['c'])==t['args'][1]
            else:
                atr=float(t['atr'])
                small=float(t['distance'])<atr*.5
                against=(int(Decimal(t['now'])*100>Decimal(t['prior'])*102)-int(t['down']))*d<0
                # Guide210 end is exclusive. Short final valuations are censored.
                cut=s.stamp(t['year'],12) if t['year']==2026 else s.stamp(t['year']+1)
                t['fast']=t['end']-t['start']<=86400 and t['end']!=cut
            crowded=sum(0<t['start']-u<=86400 for u in times[d])>=3
            times[d].append(t['start'])
            t['candle']=args
            t['reject']=[False,weak,small,body,args[2]-args[3]>2*atr,
                         float(a['volume'])<float(a['median']),crowded,against,weak and small,weak]
    assert not feats
    return dev,extra


def gt(groups):
    for j,panel in enumerate(groups):
        for i,k in enumerate(('Basis','Schluss','Abstand','Körper','Spanne','Volumen','Dichte','BTC','Schluss+Abstand','Schluss2025')):
            g=[r for r in panel if i!=9 or r['year']==2025]
            keep=[r for r in g if not r['reject'][i]]
            skip=[r for r in g if r['reject'][i]]
            fast=sum(r['fast'] for r in keep)
            yield [f'GT{131+j*10+i}',k,len(g),len(keep),fast,100*fast/len(keep),
                   sum(r['fast'] for r in skip),sum(r['base']>0 for r in skip),
                   fsum(max(0,r['base']) for r in skip),fsum(r['base'] for r in keep),
                   -fsum(r['base'] for r in skip),-fsum(r['stress'] for r in skip)]


def load():
    rows=[]
    for c in COINS+['WLD']:
        for r in s.read(c+'.csv'):
            assert r['coin']==c
            for k in ('year','start','end','side','cut'):
                r[k]=int(r[k] or 0)
            for k in ('entry','exit','funding','size','early','carry'):
                r[k]=float(r[k] or 0)
            rows.append(r)
    return rows


def diff(r,bp=11):
    if not r['cut']:
        return 0.
    alt=dict(r,exit=r['early'],funding=r['carry'])
    return 100*(s.ret(alt,bp)-s.ret(r,bp))


def lf(rows):
    g=[r for r in rows if r['coin']!='WLD']
    groups=[('Transfer',g)]+[(k,[r for r in rows if r['coin']==k]) for k in COINS+['WLD']]
    groups.extend((str(y),[r for r in g if r['year']==y]) for y in range(2024,2027))
    groups.extend((k,[r for r in g if r['side']==d]) for k,d in [('Long',1),('Short',-1)])
    for tag,key in [('Coin','coin'),('Jahr','year'),('Tag','day')]:
        def label(r):
            return r['cut']//86400 if key=='day' else r[key]
        totals=defaultdict(float)
        for r in g:
            if r['cut']:
                totals[label(r)]+=diff(r)
        top=max(totals,key=totals.get)
        groups.append(('ohne'+tag+str(top),[r for r in g if label(r)!=top]))
    for i,(tag,part) in enumerate(groups,91):
        sub=[r for r in part if r['cut']]
        values=[diff(r) for r in sub]
        baseline=fsum(100*s.ret(r,11) for r in part)
        change=fsum(values)
        yield [f'LF{i}',tag,len(part),len(sub),len(set(r['cut']//86400 for r in sub)),
               sum(v>0 for v in values),baseline,baseline+change,change,
               fsum(diff(r,22) for r in sub),change-max([0]+values)]


def pf(rows):
    g=[r for r in rows if r['coin']!='WLD']
    groups=[('Transfer',g),('WLD',[r for r in rows if r['coin']=='WLD'])]
    groups.extend((str(y),[r for r in g if r['year']==y]) for y in range(2024,2027))
    for j,(tag,part) in enumerate(groups):
        avg=mean(r['size'] for r in part)
        for i,k in enumerate(('Fix','Vol')):
            weights=[r['size'] if i else 100. for r in part]
            def net(bp):
                return fsum(w*s.ret(r,bp) for w,r in zip(weights,part))
            scaled=net(11)*(1 if i else avg/100)
            yield [f'PF{91+2*j+i}',tag,k,len(part),fsum(weights),net(5),net(11),net(22),
                   net(5)-net(11),scaled,10000*net(11)/fsum(weights)]


if __name__=='__main__':
    rows=load()
    print('# Guide360 · Historische Ergebnisse')
    table('Frühstopps, R','ID Regel N behalten früh Quote% vermieden Gewinner GewinnR Netto Δ Δ2×',gt(panels()))
    table('WLD-Übertragung, USDT','ID Gruppe N früher Tage besser Basis Neu Δ Δ2× Δex1',lf(rows))
    table('Größe und Kosten, USDT','ID Gruppe Regel N Nominal 5bp 11bp 22bp Ersparnis gleich11 NettoBP',pf(rows))


def fixed_check():
    """Post-hoc match of pre-specified flags to the original 2025 fixed portfolio."""
    from study310 import inputs,fixed
    flags_by_id={(r['coin'],r['start']):r['reject'] for r in panels()[0]}
    g=[r for r in fixed(inputs()) if r['year']==2025 and r['name']=='Trend']
    assert len(g)==160 and sum(t['fast'] for t in g)==30
    for i,k in enumerate(('Basis','Schluss','Abstand','Körper','Spanne','Volumen','Dichte','BTC','Schluss+Abstand')):
        part=[t for t in g if not flags_by_id[t['coin'],t['start']][i]]
        values=[100*s.ret(t,11) for t in part]
        yield [k,len(part),sum(t['fast'] for t in part),sum(v>0 for v in values),fsum(values)]


if __name__=='__main__':
    table('Zusatzkontrolle der 160 Trendpositionen 2025 ohne Nachbesetzung',
          'Regel N früh Gewinner USDT',fixed_check())
