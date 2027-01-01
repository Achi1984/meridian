"""Offline diagnostic study for #3660. Run in guide260."""
import csv,sys
from collections import defaultdict
from datetime import datetime,timezone
from math import fsum
from pathlib import Path
from statistics import mean

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'guide210'),str(ROOT/'guide110')]
from confirm import data
from study import load, table


def read(path):
    with open(path) as f:
        return list(csv.DictReader(f))


def stamp(year,month=1):
    return int(datetime(year,month,1,tzinfo=timezone.utc).timestamp())


def panels():
    development=data()
    for r in development:
        r.update(coin=r['symbol'][:-4],down=r['state']==-1,keep=r['dist'])
    from contextlib import chdir
    with chdir(ROOT/"guide210"):
        return development,load()


def gt(dev,transfer):
    for j,panel in enumerate([dev,transfer]):
        g=sorted([r for r in panel if r['down']],key=lambda r:(r['start'],r['coin']))
        count=sum(r['keep'] for r in g)
        groups=defaultdict(list)
        for r in g:
            groups[(r['start']//86400+3)//7,r['side']].append(r)
        for r in groups.values():
            for x in r:
                x['matched']=sum(t['keep'] for t in r)/len(r)
        for i,k in enumerate(['Basis','Filter','halb','ungerade','gerade','Pause',
                              'gleich','Woche','nurLong','nurShort']):
            w=[float([1,r['keep'],.5,1-n%2,n%2,0,count/len(g),r['matched'],
                      r['side']==1,r['side']==-1][i]) for n,r in enumerate(g)]
            a=[v*r['base'] for v,r in zip(w,g)]
            s=[v*r['stress'] for v,r in zip(w,g)]
            yield [f'GT{91+10*j+i}',('Alt','Transfer')[j],k,sum(x>0 for x in w),
                   fsum(w),fsum(a),fsum(s),fsum(sorted(a,reverse=True)[10:]),
                   fsum(a)/fsum(w) if sum(w) else '—']


def ret(r,bp):
    return (r['side']*(r['exit']-r['entry'])+r['funding']-
            (r['entry']+r['exit'])*bp/10000)/r['entry']


def block(t,side,warnings):
    return any(warnings.get(h)==-side and 1200<=t-h<4800
               for h in [t//3600*3600,t//3600*3600-3600])


def signals(dev):
    rows=read('entries.csv')
    for r in rows:
        for k in ['side','start','end']:
            r[k]=int(r[k])
        for k in ['entry','exit','funding']:
            r[k]=float(r[k])
        r.update(coin='WLD' if r['name']=='WLD' else 'ALGO',
                 year=datetime.fromtimestamp(r['start'],timezone.utc).year)
    for r in dev:
        if r['start']<stamp(r['year'],12):
            rows.append(dict(r,name='Trend',end=r['end']+14400))
    return sorted(rows,key=lambda r:(r['start'],r['name'],r['coin']))


def windows():
    rows=read(ROOT/'guide50/windows.csv')
    return rows,{int(x['ts']):int(x['side']) for x in rows if x['cluster']==x['fall']=='1'}


def lf(rows,windows,warnings):
    for i,(tag,g) in enumerate([
        ('alle',windows),('Kauf',[r for r in windows if int(r['side'])==1]),
        ('Verkauf',[r for r in windows if int(r['side'])==-1]),
        ('2024',[r for r in windows if r['day'][:4]=='2024']),
        ('2025–26',[r for r in windows if r['day'][:4]!='2024'])]):
        warn=[float(r['all0']) for r in g if int(r['ts']) in warnings]
        rest=[float(r['all0']) for r in g if int(r['ts']) not in warnings]
        yield [f'LF{i+61}',tag,len(warn),len(rest),mean(warn),mean(rest),
               mean(x>0 for x in warn)*100,mean(x>0 for x in rest)*100]
    for i,tag in enumerate(['alle','A120','A240','WLD','Trend']):
        g=[r for r in rows if tag=='alle' or r['name']==tag]
        for j,group in enumerate([g,[r for r in g if r['year']==2026]]):
            skipped=[r for r in group if block(r['start'],r['side'],warnings)]
            pnl=[ret(r,11)*100 for r in skipped]
            yield [f'LF{66+i*2+j}',tag,'2026' if j else 'alle',len(group),
                   len(skipped),sum(x>0 for x in pnl),-fsum(pnl),-fsum(ret(r,22)*100 for r in skipped)]


def fraction(xs):
    n=len(xs)
    sq=fsum(x*x for x in xs)
    if n<30 or sq==0:
        return 0.
    return max(0.,min(.1,.25*fsum(xs)/sq*n/(n+30)))


def sim(rows,warnings,bp,mode,trace=None):
    pending=iter(sorted(rows,key=lambda r:r['end']))
    nxt=next(pending,None)
    history=defaultdict(list)
    active=[]
    settled=defaultdict(float)
    pnl=[]
    duplicate=zero=warn=full=0
    peak=turn=0.
    for r in rows:
        t,name=r['start'],r['name']
        if mode=='ohne240' and name=='A240':
            continue
        while nxt and nxt['end']<t:
            history[nxt['name']].append(ret(nxt,bp))
            nxt=next(pending,None)
        active=[a for a in active if a[0]>t]
        if mode in ('Warnung','beide') and block(t,r['side'],warnings):
            warn+=1
            continue
        if any(c==r['coin'] for _,c,_ in active):
            duplicate+=1
            continue
        size=1000*fraction(history[name]) if mode in ('Kelly','beide') else 100.
        used=fsum(v for _,_,v in active)
        if size<=0:
            zero+=1
            continue
        size=min(size,300-used)
        if size<1e-8:
            full+=1
            continue
        active.append((r['end'],r['coin'],size))
        assert len({c for _,c,_ in active})==len(active)
        peak=max(peak,used+size)
        turn+=size
        pnl.append(size*ret(r,bp))
        if trace is not None:
            trace.append((name,size,pnl[-1],t,r["coin"]))
        settled[r['end']]+=pnl[-1]
    high=eq=1000.
    dd=0.
    for t in sorted(settled):
        eq+=settled[t]
        high=max(high,eq)
        dd=max(dd,high-eq)
    assert peak<=300.0000001 and len(pnl)+duplicate+zero+warn+full==sum(
        mode!='ohne240' or r['name']!='A240' for r in rows)
    return [len(pnl),duplicate,zero,full,warn,turn,eq,dd,eq-fsum(sorted(pnl,reverse=True)[:3])]


def pf(rows,warnings):
    for i,year in enumerate((2024,2025,2026)):
        g=[r for r in rows if r['year']==year]
        for j,mode in enumerate(('Fix','Kelly','Warnung','beide','ohne240')):
            a=sim(g,warnings,11,mode)
            b=sim(g,warnings,22,mode)
            yield [f'PF{61+5*i+j}',year,mode,*a,b[6]]


if __name__=='__main__':
    dev,transfer=panels()
    rows=signals(dev)
    w,alerts=windows()
    print('# Guide260 · Ergebnisse')
    table('BTC-Abwärtstrades in R','ID Gruppe Regel N Einheiten Netto 2× ex10 R/Einheit',gt(dev,transfer))
    items=list(lf(rows,w,alerts))
    table('Gegenposition, positive Werte bedeuten Belastung','ID Teil Warn Rest bpWarn bpRest %Warn %Rest',items[:5])
    table('Einstiegssperre bei 100 USDT Nominal je Signal','ID Teil Jahr N gesperrt Gewinner Δ Δ2×',items[5:])
    table('Gemeinsames Budget in USDT','ID Jahr Regel N Doppel Null Voll Warn Nominalsumme Ende DD ex3 Ende2×',pf(rows,alerts))
    def attribution():
        for year in (2024,2025,2026):
            for mode in ('Fix','Kelly'):
                trace=[]
                result=sim([r for r in rows if r['year']==year],alerts,11,mode,trace)
                assert abs(fsum(v[2] for v in trace)+1000-result[6])<1e-8
                for name in ('A120','A240','Trend','WLD'):
                    part=[x for x in trace if x[0]==name]
                    yield [year,mode,name,len(part),fsum(v[1] for v in part),fsum(v[2] for v in part)]
    table('Beitragsrechnung für PF61–75','Jahr Modus Strategie N Nominalsumme Netto',attribution())

    def order_check():
        for year in (2024,2025,2026):
            g=[r for r in rows if r['year']==year]
            at=lambda name: {r['start'] for r in g if r['name']==name}
            swapped=sorted(g,key=lambda r:(r['start'],r['name']!='A240'))
            trace=[]
            result=sim(swapped,alerts,11,'Fix',trace)
            yield [year,len(at('A240')),len(at('A120')&at('A240')),
                   sum(x[0]=='A240' for x in trace),result[6],sim(swapped,alerts,22,'Fix')[6]]
    table('Nachträgliche Reihenfolgekontrolle mit ALGO 240 zuerst',
          'Jahr Signale240 zeitgleich ausgeführt240 Ende Ende2×',order_check())
