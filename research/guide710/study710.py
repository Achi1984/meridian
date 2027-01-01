"""Offline summaries. No connections to accounts."""
from math import fsum
from collections import defaultdict
from prepare710 import ROOT,read,json,stamp
from study410 import table

def gt(check=None):
    rows=read('breadth.csv')
    for r in rows:
        peers=json.loads(r['peers'])
        a,b=float(r['asset']),float(r['btc'])
        r.update(wide=sum(p<0 for p in peers)*2>len(peers),weak=a<b)
        r['both']=r['wide'] and r['weak'] and b<-.02
        if check:
            check(a,b,peers,r['both'])
    for j,p in enumerate(('Alt','Transfer')):
        g=[r for r in rows if r['panel']==p]
        groups=[('Alle',g)]
        for field in ('wide','weak','both'):
            groups.extend((field+str(int(k)),[r for r in g if r[field]==k]) for k in (True,False))
        groups.extend([('26beide',[r for r in g if r['year']=='2026' and r['both']]),
                       ('26Rest',[r for r in g if r['year']=='2026' and not r['both']]),
                       ('24–25beide',[r for r in g if r['year']!='2026' and r['both']])])
        for i,(tag,group) in enumerate(groups):
            v=[float(r['net']) for r in group]
            w=[float(r['double']) for r in group]
            yield [f'GT{271+j*10+i}',p,tag,len(v),sum(x>0 for x in v),fsum(v),fsum(w),
                   2*fsum(w)-fsum(v),fsum(sorted(v)[:-1]) if v else '-']


def data():
    d=defaultdict(list)
    for path in (ROOT/'guide610/trades.csv',ROOT/'guide660/SOL.csv','trades.csv'):
        for r in read(path):
            if 'year' in r:
                r.update(coin='SOL',window=r['year'])
            r.setdefault('coin','WLD')
            for k in ('start','end','side','rising'):
                r[k]=int(r[k])
            for k in ('entry','exit','funding','size'):
                r[k]=float(r[k])
            for mode in r['modes'].split('+'):
                d[r['coin'],mode,r['window']].append(r)
    return d


def result(r,amount):
    e=r['entry']
    x=r['exit']
    return amount*(r['side']*(x-e)+r['funding'])/e,amount*((5 if r['kind']=='maker' else 11)+11*x/e)/10000


def lf(d):
    for j,c in enumerate(('WLD','SOL')):
        for i,k in enumerate(('Haupt','2024','2025','2026','23','D24','D25','BN','OKX','Dec')):
            rows=[r for name in (('2024','2025','2026') if k=='Haupt' else (k,)) for r in d[c,'neutral',name]]
            assert rows and all(r['kind']=='active' for r in rows)
            pairs=[result(r,r['size']) for r in rows]
            v=[a-b for a,b in pairs]
            net=fsum(v)
            cost=fsum(b for a,b in pairs)
            yield [f'LF{231+j*10+i}',c,k,len(v),sum(r['side']==1 for r in rows),cost,net,
                   net-cost,net-2*cost,fsum(sorted(v)[:-3])]


def allocate(rows,cap):
    active={}
    selected=[]
    peak=0.
    for i,(t,end,c,size) in enumerate(rows):
        active={k:v for k,v in active.items() if v[0]>t}
        used=fsum(a[1] for a in active.values())
        if c in active or used+size>cap:
            continue
        selected.append(i)
        active[c]=(end,size)
        peak=max(peak,used+size)
    return selected,peak


def pf(d,check=None):
    for j,windows in enumerate([('2024','2025','2026'),('23','D24','D25')]):
        for i,(tag,mode,cap) in enumerate([('Kontrolle','neutral',200),('Vol','neutral',100),
                                          ('Limit','maker',100),('Mix','mix',100),('Halb','mix',100)]):
            g=sorted([r for c in ('WLD','SOL') for k in windows for r in d[c,mode,k]],
                     key=lambda r:(r['start'],r['coin']!='WLD'))
            events=[(r['start'],r['end'] if r['kind']!='miss' else r['start']+60,r['coin'],
                     r['size']*(.5 if tag=='Halb' and r['rising'] else 1)) for r in g]
            chosen,peak=allocate(events,cap)
            if check:
                check(events,cap,chosen)
            fills=[k for k in chosen if g[k]['kind']!='miss']
            times=defaultdict(float)
            parts=defaultdict(float)
            fees=[]
            values=[]
            triple=[]
            without=0.
            for k in fills:
                r=g[k]
                gross,fee=result(r,events[k][3])
                times[r['end']]+=gross-fee
                parts[r['coin']]+=gross-fee
                fees.append(fee)
                values.append(gross-fee)
                triple.append(gross-3*fee)
                if not stamp(2025)<=r['start']<stamp(2026):
                    without+=gross-fee
            equity=top=1000.
            dd=0.
            for t in sorted(times):
                equity+=times[t]
                top=max(top,equity)
                dd=max(dd,top-equity)
            v,cost=fsum(values),fsum(fees)
            yield [f'PF{161+5*j+i}','Haupt' if not j else 'Zusatz',tag,len(values),len(g)-len(chosen),
                   len(chosen)-len(fills),peak,parts['WLD'],parts['SOL'],cost,v,v-cost,v-2*cost,
                   dd,fsum(sorted(values)[:-3]),fsum(sorted(triple)[:-3]),without]


def match(d):
    for c in ('WLD','SOL'):
        a,b=({(r['start'],r['side']):r for r in d[c,'neutral',k]} for k in ('BN','OKX'))
        shared=a.keys()&b.keys()
        def net(rows):
            return fsum(x-y for x,y in (result(rows[k],rows[k]['size']) for k in shared))
        yield [c,len(shared),len(a)-len(shared),len(b)-len(shared),net(a),net(b)]


if __name__=='__main__':
    d=data()
    print('# Guide710 · Ergebnisse')
    table('Handelsfenster in USDT','ID Coin Fenster N Long Kosten Netto 2× 3× ex3',lf(d))
    table('Gleiche Einstiegszeit und Richtung im Börsenvergleich','Coin Gleich NurBN NurOKX GleichBN GleichOKX',match(d))
    table('Gemeinsames Konto in USDT','ID Fenster Regel N Blockiert Verpasst Spitze WLD SOL Kosten Netto 2× 3× DD ex3 3×ex3 ex2025',pf(d))
    table('Short-Beiträge in R','ID Gruppe Bedingung N Gewinner Netto 2× 3× ex1',gt())
