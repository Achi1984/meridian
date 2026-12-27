"""Reconcile paths, effect attribution and bootstrap endpoints using separate calculations."""
import csv,sys,math,random
from pathlib import Path
from statistics import mean,quantiles
import rotation161 as r
import claude166,copilot161


def close(x,y):
    if not math.isclose(x,float(y),abs_tol=1e-6,rel_tol=0):
        raise ValueError((x,y))


def verify(root,prev,prices,out):
    with (out/'change176.csv').open() as f:
        summary={(int(x['bp']),int(x['year'])):x for x in csv.DictReader(f)}
    with (out/'months162.csv').open() as f:
        month_rows=list(csv.DictReader(f))
    if len(month_rows)!=60:
        raise ValueError('month coverage')
    seen=set()
    for bp in (7,14):
        rows=list(r.sample(root,prev,r.replay.load_btc(prices),bp))
        for cell in month_rows:
            if int(cell['bp'])!=bp:
                continue
            g=[v for v in rows if (v['year'],v['month'])==(int(cell['year']),int(cell['month']))]
            close(len(g),cell['n'])
            close(sum(v['net'] for v in g),cell['net'])
            close(float(cell['gross'])-float(cell['cost'])+float(cell['funding']),cell['net'])
        for x in rows:
            key=bp,x['entry'],x['symbol']
            if key in seen:
                raise ValueError('duplicate')
            seen.add(key)
            a=x['entry']
            p,f=r.risk51.path(root,'OKX',x['symbol'],a,a+86400000)
            path=[]
            for t in range(a+900000,a+86400001,900000):
                funding=sum(p[k]*f[k] for k in range(a+900000,t+1,900000) if k in f)
                path.append(100*(p[t]-p[a]-(p[t]+p[a])*bp/10000-funding)/p[a])
            for v,w in zip(x['path'],path):
                close(v,w)
            for k,v in zip(('peak','delay','run','net'),claude166.describe(x['path']),strict=True):
                close(v,x[k])
        for y in (2025,2026):
            item=summary[bp,y]
            a,b=([x['net'] for x in rows if x['year']==yr] for yr in (2024,y))
            f,m=copilot161.effects(len(a),mean(a),len(b),mean(b))
            close(f,item['frequency'])
            close(m,item['per_trade'])
            close(sum(b)-sum(a),item['delta_sum'])
            rng=random.Random(20161)
            months={(yr,j):[x['net'] for x in rows if x['year']==yr and x['month']==j]
                    for yr in (2024,y) for j in range(2,12)}
            diffs=[]
            for _ in range(10000):
                ids=[int(rng.random()*10)+2 for _ in range(10)]
                u,v=([x for j in ids for x in months[yr,j]] for yr in (2024,y))
                if u and v:
                    diffs.append(math.fsum(v)/len(v)-math.fsum(u)/len(u))
            limits=quantiles(diffs,n=40,method='inclusive')
            close(limits[0],item['low'])
            close(limits[-1],item['high'])
            close(len(diffs),item['valid'])
    if len(seen)!=300:
        raise ValueError('sample')
    print('300 paths, 28800 marks, four decompositions and four bootstrap intervals verified')


if __name__=='__main__':
    verify(*map(Path,sys.argv[1:]))
