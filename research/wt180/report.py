import csv,json
from collections import defaultdict
from datetime import datetime,timezone
from math import prod
from pathlib import Path
from statistics import median
from run import select
markets='SOL extra ETH XRP DOT WLD'.split()

def read(s):
    return json.loads(Path(s+'.json').read_text())

def day(r):
    return datetime.fromtimestamp(r['t']/1000,timezone.utc).date().isoformat()

def value(rows,n=1):
    return 150*prod(1+r['r']+(n-1)*(r['z']-r['r']) for r in rows)

def summary(name,path):
    rows=[r for r in path if r['r'] is not None]
    byday=defaultdict(list)
    equity=peak=150
    dd=loss=streak=0
    for r in rows:
        byday[day(r)].append(r)
        equity*=1+r['r']
        peak=max(peak,equity)
        dd=max(dd,1-equity/peak)
        loss=loss+1 if r['r']<0 else 0
        streak=max(streak,loss)
    best=sorted(byday,key=lambda k:value(byday[k]),reverse=True)[:3]
    return [name,len(rows),len(path)-len(rows),len(byday),sum(r['r']>0 for r in rows),
            *[round(x,4) for x in (equity,100*dd,value(rows,2),value(rows,3),
            value([r for r in rows if day(r) not in best]))],streak,' '.join(best)]

def main():
    report=[]
    for s in markets:
        cover,rows=read(s)
        print(s,len(cover),len(rows),'errors',[(k,v['error'][:90]) for k,v in cover.items() if 'error' in v][:6])
        baseline=list(select(rows,False))
        post=[r for r in baseline if r['btc']>r['prior']]
        gated=list(select(rows))
        if s=='SOL':
            for key,group in [('base',baseline),('post',post),('new',[r for r in gated if r not in post]),
                              ('lost',[r for r in post if r not in gated]),
                              ('ex2025',[r for r in gated if day(r)[:4]!='2025'])]:
                report.append(summary(key,group))
            quotes=read('book')
            assert len(quotes)==len(gated)
            spread=[]
            delta=[]
            full=0
            for r,(t,d,qty,age,b,a,bq,aq) in zip(gated,quotes):
                assert (t,d)==(r['t'],r['d'])
                if age is None: continue
                assert 0<=age<=1000000
                spread.append(20000*(a-b)/(a+b))
                delta.append(d*((a if d==1 else b)/r['p']-1)*10000)
                full+=qty<=(aq if d==1 else bq)
            if spread:
                print('quotes,full,spread,delta,worst,over7',len(spread),full,median(spread),median(delta),max(delta),sum(x>7 for x in delta))
        if s!='extra':
            report.append(summary(s,gated))
        if s in ('SOL','extra'):
            for yr in sorted({k[:4] for k in cover}):
                report.append(summary(s+yr,[r for r in gated if day(r)[:4]==yr]))
    with open('results.csv','w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow('series trades missing days wins end dd_pct double triple minus3 streak top_days'.split())
        w.writerows(report)
if __name__=='__main__':
    main()
