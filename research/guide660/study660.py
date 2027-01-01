"""Offline summaries. A cross-market sum is not a shared account."""
from datetime import datetime,timezone
from math import fsum
from collections import defaultdict
from prepare660 import read,ROOT,COINS
from study410 import table

def gt():
    rows=read('trend.csv')
    raw=read(ROOT/'guide510/shorts.csv')
    for j,p in enumerate(('Alt','Transfer')):
        g=[r for r in rows if r['panel']==p]
        groups=[]
        for year in ('alle','2026'):
            for k,mode in enumerate(('Basis','Voll','Schnell','Langsam')):
                groups.append((year,mode,[r for r in g if int(r['mask'])&(1<<k)
                                          and (year=='alle' or r['year']==year)]))
        for fast in (True,False):
            group=[]
            for r in raw:
                if r['panel']==p and float(r['drop'])>=2:
                    a,b,c=(float(r[k]) for k in ('c8','c11','c14'))
                    if (b-c>a-b)==fast:
                        group.append(dict(r,double=r['stress']))
            groups.append(('Fälle','Schnell' if fast else 'Langsam',group))
        for i,(tag,mode,group) in enumerate(groups):
            v=[float(r['net']) for r in group]
            w=[float(r['double']) for r in group]
            if mode=='Basis':
                baseline=fsum(v)
            yield [f'GT{251+10*j+i}',p,tag,mode,len(v),sum(int(r['fast']) for r in group),
                   sum(x>0 for x in v),fsum(v),fsum(w),2*fsum(w)-fsum(v),
                   fsum(v)-baseline if tag!='Fälle' else '-']


def trades(extra=False):
    data=defaultdict(list)
    for c in COINS+['WLD']:
        paths=[(c+'.csv',False),(ROOT/f'guide360/{c}.csv',True)] if c!='WLD' else [(ROOT/'guide610/trades.csv',False)]
        for path,base in paths:
            for r in read(path):
                if c=='WLD':
                    if (len(r['window'])!=4)!=extra:
                        continue
                    r['year']=2000+int(r['window'][-2:])
                if base:
                    r.update(kind='active',modes='base',rising=0)
                for k in ('side','start','end','rising','year'):
                    r[k]=int(r[k])
                for k in ('entry','exit','funding','size'):
                    r[k]=float(r[k])
                r['coin']=c
                for m in r['modes'].split('+'):
                    data[c,m].append(r)
    return data


def metric(g,rule='vol',check=None):
    v=[]
    costs=[]
    misses=makers=0
    for r in g:
        if r['kind']=='miss':
            misses+=1
            continue
        maker=r['kind']=='maker'
        makers+=maker
        amount=100 if rule=='fixed' else r['size']*(.5 if rule=='half' and r['rising'] else 1)
        e,x=r['entry'],r['exit']
        gross=amount*(r['side']*(x-e)+r['funding'])/e
        fee=amount*((5 if maker else 11)+11*x/e)/10000
        if check:
            check(r,amount,maker,gross-3*fee)
        v.append((r,gross-fee,gross-3*fee))
        costs.append(fee)
    net=fsum(z for r,z,w in v)
    total=fsum(w for r,z,w in v)
    def without(key):
        groups=defaultdict(list)
        for r,z,w in v:
            groups[key(r)].append(w)
        return total-max(fsum(a) for a in groups.values()) if len(groups)>1 else '-'
    years=[fsum(w for r,z,w in v if r['year']==y) for y in (2024,2025,2026)]
    return [len(v),makers,misses,fsum(costs),net,net-fsum(costs),total,
            fsum(sorted(w for r,z,w in v)[:-3]),
            without(lambda r:datetime.fromtimestamp(r['start'],timezone.utc).strftime('%Y-%m')),
            without(lambda r:r['coin']),*years]


def lf(d,check=None):
    for j,c in enumerate(COINS):
        for i,m in enumerate(('base','neutral')):
            a=metric(d[c,m],check=check)
            yield [f'LF{211+2*j+i}',c,m,a[0],*a[3:8],*a[10:]]


def pf(d,check=None):
    for j,coins in enumerate((['WLD'],COINS)):
        for i,(label,m,rule) in enumerate([('Fix','neutral','fixed'),('Vol','neutral','vol'),
                ('Limit','maker','vol'),('Mix','mix','vol'),('Halb','mix','half')]):
            g=[r for c in coins for r in d[c,m]]
            yield [f'PF{151+5*j+i}','WLD' if j==0 else 'Transfer',label,*metric(g,rule,check)]


if __name__=='__main__':
    d=trades()
    print('# Guide660 · Ergebnisse')
    table('WLD-Regel auf weiteren Märkten in USDT','ID Coin Regel N Kosten Netto 2× 3× ex3 2024³ 2025³ 2026³',lf(d))
    table('Ausführung in USDT','ID Gruppe Regel N Maker Verpasst Kosten Netto 2× 3× ex3 exMonat exCoin 2024³ 2025³ 2026³',pf(d))
    table('2-ATR-Varianten in R','ID Gruppe Zeitraum Veto N Früh Gewinner Netto 2× 3× Δ',gt())
    d2=trades(True)
    table('Nachträgliche WLD-Kontrolle in Zusatzfenstern, USDT','Regel N Maker Verpasst Kosten Netto 2× 3× ex3 exMonat',
          [[x[2],*x[3:12]] for x in list(pf(d2))[:5]])
    table('Zusatzdiagnose je Ausführung bei 3× Kosten in USDT','Coin Fix Vol Limit Mix Halb',
          [[c,*[metric(d[c,m],r)[6] for m,r in [('neutral','fixed'),('neutral','vol'),('maker','vol'),
                                                  ('mix','vol'),('mix','half')]]] for c in COINS])
