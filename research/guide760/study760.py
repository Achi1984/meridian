"""Offline diagnostic summaries for #3883."""
import sys,json
from pathlib import Path
from math import fsum
from collections import defaultdict
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'guide710'))
from study710 import read,table,data,result,stamp
from prepare710 import save,active_signals,run,prices,STEP
from fetch760 import ts

def momentum():
    out=[]
    prices4={}
    for i in range(10):
        with open(ROOT/f'guide410/part{i}') as f:
            for k,c,y,*a in map(json.loads,f):
                if k=='gt' and y>=2024:
                    prices4[c,y]={r[0]:r[4] for r in a[0]}
    for r in read(ROOT/'guide710/breadth.csv'):
        c,t,y=r['coin'],int(r['start']),int(r['year'])
        def returns(coin):
            b=prices4[coin,y]
            x,z,w=[b[t-i*STEP] for i in (1,7,13)]
            return x/z-1,z/w-1
        out.append([r['panel'],c,t,y,r['net'],r['double'],*returns(c),*returns('BTC')])
    save('momentum','panel coin start year net double a p b q',out)


def gt(check=None):
    rows=read('momentum.csv')
    for r in rows:
        a,p,b,q=[float(r[k]) for k in ('a','p','b','q')]
        first,second=b>q,a-b>p-q
        if check:
            check(a,p,b,q,(first,second))
        r.update(BTC=first,Rel=second,Beide=first and second)
    for j,p in enumerate(('Alt','Transfer')):
        g=[r for r in rows if r['panel']==p]
        groups=[('Alle',g)]
        for tag in ('BTC','Rel','Beide'):
            groups.extend((tag+str(int(k)),[r for r in g if r[tag]==k]) for k in (True,False))
        groups.extend((str(y),[r for r in g if r['Beide'] and int(r['year'])==y]) for y in range(2024,2027))
        for i,(tag,s) in enumerate(groups):
            v=[float(r['net']) for r in s]
            w=[float(r['double']) for r in s]
            yield [f'GT{291+j*10+i}',p,tag,len(s),sum(x>0 for x in v),fsum(v),fsum(w),
                   2*fsum(w)-fsum(v),fsum(sorted(v)[:-1]) if v else '-']


def blocked(closed,now):
    day=now//86400*86400
    events=defaultdict(list)
    for t,v in closed:
        if day<=t<=now:
            events[t].append(v)
    total=0.
    for t in sorted(events):
        total+=fsum(events[t])
        if total<=-5:
            return True
    return False


def simulate(rows,mode,check=None):
    active={}
    closed=[]
    events=defaultdict(float)
    parts={'SOL':0.,'WLD':0.}
    block=miss=stop=reduced=0
    peak=0.
    for r in sorted(rows,key=lambda a:(a['start'],a['coin']!='WLD')):
        t,c=r['start'],r['coin']
        active={k:x for k,x in active.items() if x[0]>t}
        if mode in ('Stop','Kombi'):
            past=[(u,v) for u,_,v,_ in closed if u<=t]
            pause=blocked(past,t)
            if check:
                check(past,t,pause)
            if pause:
                stop+=1
                continue
        half=mode=='SOL50' and c=='SOL'
        if mode in ('Dynamisch','Kombi'):
            day=t//86400*86400
            net={k:fsum(v for u,coin,v,_ in closed if day-30*86400<=u<day and coin==k) for k in parts}
            half=net[c]<max(net.values())
        size=r['size']*(.5 if half else 1.)
        total=fsum(x[1] for x in active.values())+size
        if c in active or total>100:
            block+=1
            continue
        peak=max(peak,total)
        if r['kind']=='miss':
            active[c]=(t+60,size)
            miss+=1
            continue
        reduced+=half
        active[c]=(r['end'],size)
        gross,cost=result(r,size)
        v=gross-cost
        parts[c]+=v
        closed.append((r['end'],c,v,cost))
        events[r['end']]+=v
    equity=top=1000.
    dd=0.
    for t in sorted(events):
        equity+=events[t]
        top=max(top,equity)
        dd=max(dd,top-equity)
    assert len(closed)+block+miss+stop==len(rows) and peak<=100
    v=fsum(x[2] for x in closed)
    cost=fsum(x[3] for x in closed)
    return [len(closed),reduced,block,miss,stop,parts['WLD'],parts['SOL'],cost,v,v-cost,v-2*cost,dd,
            fsum(sorted(x[2]-2*x[3] for x in closed)[:-3])]


MODES=['Basis','SOL50','Dynamisch','Stop','Kombi']
def pf(check=None):
    from contextlib import chdir
    with chdir(ROOT/'guide710'):
        d=data()
    for j,windows in enumerate([('2024','2025','2026'),('23','D24','D25')]):
        g=[r for c in ('WLD','SOL') for k in windows for r in d[c,'mix',k]]
        for i,m in enumerate(MODES):
            yield [f'PF{171+5*j+i}','Haupt' if not j else 'Zusatz',m,*simulate(g,m,check)]


def okrows():
    rows=read('okx.csv')
    for r in rows:
        for k in ('year','start','end','side'):
            r[k]=int(r[k])
        for k in ('entry','exit','funding','size'):
            r[k]=float(r[k])
    return rows


def lf():
    from contextlib import chdir
    with chdir(ROOT/'guide710'):
        d=data()
    ok=[r for r in okrows() if r['coin']=='WLD']
    for i,period in enumerate(('Haupt',2024,2025,2026,2023)):
        years=(2024,2025,2026) if i==0 else (period,)
        bn=[r for y in years for r in d['WLD','neutral',str(y) if y!=2023 else '23']]
        group=[r for r in ok if r['year'] in years]
        for j,(label,g) in enumerate([('BN',bn),('OKX',group),('OKX-L',[r for r in group if r['side']==1]),
                                     ('OKX-S',[r for r in group if r['side']==-1])]):
            pairs=[result(r,r['size']) for r in g]
            v=[a-b for a,b in pairs]
            net=fsum(v)
            cost=fsum(b for a,b in pairs)
            yield [f'LF{251+4*i+j}',period,label,len(g),cost,net,net-cost,net-2*cost,
                   fsum(sorted(v)[:-3]),fsum(r['funding']*r['size']/r['entry'] for r in g)]


def depth():
    spec=json.loads(Path('spec.json').read_text())
    assert spec['ctValCcy']=='WLD' and all(float(spec[k])==1 for k in ('ctVal','lotSz','minSz','ctMult'))
    entries={int(r['start'])*1000:r for r in read(ROOT/'guide710/trades.csv') if r['coin']=='WLD' and r['window']=='OKX'}
    for key,row in json.loads(Path('depth.json').read_text()).items():
        t=int(key)
        start=t//1800000*1800000
        r=entries[start]
        s=int(r['side'])
        e=float(r['entry'])
        qty=int(float(r['size'])/e)
        mid=(float(row[2])+float(row[5]))/2
        left=qty
        value=0.
        assert min(map(int,row[:2]))>=t and 0<float(row[2])<float(row[5])
        for j in range(50):
            k=2+6*j+(3 if s==1 else 0)
            take=min(left,float(row[k+1]))
            value+=take*float(row[k])
            left-=take
            if left==0:
                break
        assert left==0
        avg=value/qty
        yield [start//1000,t-start,int(row[1])-t,int(row[0])-t,s,qty,j+1,
               f'{avg:.6f}',s*(avg/mid-1)*10000,s*(avg/e-1)*10000]


if __name__=='__main__':
    print('# Guide760 · Einzelergebnisse')
    table('WLD in USDT','ID Fenster Börse N Kosten Netto 2× 3× ex3 Funding',lf())
    table('Historisches OKX-Buch am Einstieg','StartUTC_s Latenz_ms Börse_ms Empfang_ms Seite WLD Stufen VWAP BPmid BPopen',depth())
    cols='Regel N Halb Budget Limit Sperre WLD SOL Kosten Netto 2× 3× DD 3×ex3'
    table('PF164 in USDT','ID Fenster '+cols,pf())
    okrows_26=[r for r in okrows() if r['year']==2026]
    table('Zusatzkontrolle OKX 2026 mit aktiven Einstiegen in USDT',cols,([m,*simulate(okrows_26,m)] for m in MODES))
    table('Trendwechsel in R','ID Gruppe Bedingung N Gewinner Netto 2× 3× ex1',gt())
    def yearly():
        for p in ('Alt','Transfer'):
            for y in range(2024,2027):
                g=[r for r in read('momentum.csv') if r['panel']==p and int(r['year'])==y]
                row=[]
                for signal in ('btc','rel'):
                    group=[]
                    for r in g:
                        a,z,b,q=[float(r[k]) for k in ('a','p','b','q')]
                        if (b>q if signal=='btc' else a-b>z-q):
                            group.append(float(r['net']))
                    row.extend([len(group),fsum(group) if group else '-'])
                yield [p,y,len(g),*row]
    table('Zusatzdiagnose der Einzelsignale in R','Gruppe Jahr Gesamt BTC_N BTC_R Rel_N Rel_R',yearly())
