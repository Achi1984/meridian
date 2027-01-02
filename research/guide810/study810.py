"""Offline evaluation, no account connections. All times UTC."""
import csv,json,hashlib
from pathlib import Path
from datetime import datetime,timezone
from math import fsum,isclose
from collections import defaultdict
HERE=Path(__file__).resolve().parent
MAIN=['2024','2025','2026']
OTHER=['23','D24','D25']

def parse(r):
    d=dict(r)
    for k in ('start','end','side'):
        d[k]=int(d[k])
    for k in ('entry','exit','size','funding'):
        d[k]=float(d[k])
    e,x,n=d['entry'],d['exit'],d['size']
    assert min(n,e,x)>0 and d['side'] in (-1,1) and d['kind'] in ('miss','maker','active')
    d['gross']=n/e*((x-e)*d['side']+d['funding'])
    d['cost']=n*((5 if d['kind']=='maker' else 11)+11*x/e)/10000
    return d

def read():
    for path,c in [('610/trades','WLD'),('660/SOL','SOL'),('710/trades',None),('760/okx',None)]:
        with open(HERE.parent/('guide'+path+'.csv')) as f:
            for row in csv.DictReader(f):
                venue='OKX' if path.startswith('760') else 'BN'
                yield parse(dict(row,venue=venue,coin=c or row['coin'],window=row.get('window',row.get('year')),modes=row.get('modes','neutral').split('+')))

def replay(rows,dynamic,ranking_cost=1):
    fills=[]
    occupied={}
    gains=defaultdict(list)
    for r in sorted(rows,key=lambda a:(a['start'],a['coin']!='WLD')):
        t,c=r['start'],r['coin']
        day=t//86400
        other='SOL' if c=='WLD' else 'WLD'
        def pnl(k):
            return fsum(v for d in range(day-30,day) for v in gains.get((k,d),()))
        factor=.5 if dynamic and pnl(c)<pnl(other) else 1.
        amount=r['size']*factor
        occupied={k:v for k,v in occupied.items() if v[0]>t}
        if c in occupied or amount+sum(x[1] for x in occupied.values())>100:
            continue
        if r['kind']=='miss':
            occupied[c]=(t+60,amount)
            continue
        occupied[c]=(r['end'],amount)
        net=factor*(r['gross']-r['cost'])
        gains[c,r['end']//86400].append(net-(ranking_cost-1)*r["cost"]*factor)
        fills.append((t,c,amount,r['end'],net,r['cost']*factor))
    return fills

def stats(fills):
    events=defaultdict(float)
    for _,_,_,t,v,_ in fills:
        events[t]+=v
    top=eq=dd=0
    for t in sorted(events):
        eq+=events[t]
        top=max(top,eq)
        dd=max(dd,top-eq)
    stressed=[v-2*k for *_,v,k in fills]
    return [len(fills),eq,dd,fsum(stressed),fsum(sorted(stressed)[:-3]) if len(fills)>3 else '–']

def digest(fills):
    return hashlib.sha256(''.join(f'{t}:{c}:{s:.8f}\n' for t,c,s,*_ in fills).encode()).hexdigest()

def groups(rows):
    for w in [MAIN,OTHER,*[[y] for y in MAIN]]:
        yield '+'.join(w),[r for r in rows if 'mix' in r['modes'] and r['window'] in w]

def shorts(rows,venue):
    return [r for r in rows if r['coin']=='WLD' and r['venue']==venue and r['window'] in ('23','2023','2024','2025') and 'neutral' in r['modes'] and r['side']==-1]

def cuts(s):
    def dt(r):
        return datetime.fromtimestamp(r['start'],timezone.utc)
    yield 'Gesamt',s
    for y in range(2023,2026):
        yield str(y),[r for r in s if dt(r).year==y]
    for y in range(2023,2026):
        for h in (1,2):
            yield f'{y} H{h}',[r for r in s if dt(r).year==y and 1+(dt(r).month>6)==h]

def table(header,rows):
    print('\n| '+' | '.join(header.split())+' |')
    print('|'+'---|'*len(header.split()))
    for r in rows:
        assert len(r)==len(header.split())
        print('| '+' | '.join(f'{x:.3f}' if isinstance(x,float) else str(x) for x in r)+' |')

def summary(rows):
    gt,lf=[],[]
    for v in ('BN','OKX'):
        for label,s in cuts(shorts(rows,v)):
            i=len(gt)
            a,b=[f'GT{311+i}',v,label,len(s)],[f'LF{271+i}',v,label,len(s)]
            if not s:
                gt.append(a+['–']*5)
                lf.append(b+['–']*5)
                continue
            assert all(r['kind']=='active' for r in s)
            funding=fsum(r['funding']*r['size']/r['entry'] for r in s)
            cost=fsum(r['cost'] for r in s)
            net=[r['gross']-r['cost'] for r in s]
            total=fsum(net)
            gt.append(a+[sum(x>0 for x in net),total+cost-funding,funding,cost,total])
            lf.append(b+[total-cost,total-2*cost,fsum(sorted(net)[:-3]),fsum(sorted(r['gross']-3*r['cost'] for r in s)[:-3]),11*(total+cost)/cost])
    return gt,lf

def book(rows):
    for year in range(2023,2026):
        r=min((r for r in shorts(rows,'OKX') if r['window']==str(year)),key=lambda a:a['start'])
        quotes=json.loads((HERE/f'book{year}.json').read_text())
        n=int(r['size']/r['entry'])
        for key in ('start','end'):
            buy=key=='end'
            for lag in (0,250,1000):
                t=r[key]*1000+lag
                rec,ex,*q=map(float,quotes[str(t)])
                assert t<=min(rec,ex)<=max(rec,ex)<=t+5000 and q[0]<q[3] and n>0
                remaining=n
                total=0.
                for k in range(0,len(q),6):
                    i=k+3*buy
                    price,units=q[i:i+2]
                    assert price>0 and units>=0
                    use=min(remaining,units)
                    total+=use*price
                    remaining-=use
                    if remaining==0:
                        break
                assert not remaining
                mid=(q[0]+q[3])/2
                diff=(1 if buy else -1)*(total/n/mid-1)*10000
                vsopen='–' if buy else (1-total/n/r['entry'])*10000
                yield [year,key,lag,n,q[3*buy+1],k//6+1,round(total/n,7).__str__(),diff,vsopen]

def portfolio(rows):
    for i,(tag,g) in enumerate(groups(rows)):
        for mode in (False,True):
            yield [f'PF{181+2*i+mode}',tag,'PF173' if mode else 'Basis',*stats(replay(g,mode)),stats(replay(g,mode,3))[3]]

def extra(rows):
    path=HERE/'dec.json'
    if not path.exists():
        return
    packet=json.loads(path.read_text())
    assert packet['funding_available'] is False
    dec=list(map(parse,packet['rows']))
    ref=[r for r in rows if r['window']=='2026' and 'mix' in r['modes']]
    cutoff=int(datetime(2026,12,1,tzinfo=timezone.utc).timestamp())
    for name,g in [('kalt',dec),('Vorlauf',ref+dec)]:
        for mode in (False,True):
            fills=[f for f in replay(g,mode) if f[0]>=cutoff]
            yield [name,'PF173' if mode else 'Basis',*stats(fills)]

if __name__=='__main__':
    rows=list(read())
    gt,lf=summary(rows)
    print('# Guide810 · USDT, historische Simulation\n\n## PF173 und Basis')
    table('ID Zeitraum Regel N Netto DD 3× 3×ex3 3×Neuberechnung',portfolio(rows))
    if (HERE/'dec.json').exists():
        print('\n## Dezember 2026 ohne Dezember-Funding')
        table('Start Regel N Ergebnis DD 3× 3×ex3',extra(rows))
    print('\n## WLD-Short vor 2026')
    table('ID Börse Zeitraum N Gewinner Kurs Funding Kosten Netto',gt)
    print('\n## Kostenstress')
    table('ID Börse Zeitraum N 2× 3× ex3 3×ex3 Gewinnschwelle_bp',lf)
    print('\n## OKX-Buchtiefe, end nur Zeitreferenz')
    table('Jahr Zeitpunkt ms Menge Stufe1 Stufen VWAP bp_Mitte bp_Einstieg',book(rows))
