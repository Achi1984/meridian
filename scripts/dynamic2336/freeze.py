import csv,json,gzip,sys
from datetime import date,timedelta
from pathlib import Path
import numpy as np
from signals import exits,weights,result

def inputs(root):
    cases={(r['coin'],r['day']):r for i in range(2)
        for r in csv.DictReader((root/'stop'/f'cases{i}.csv').open()) if not r['error']}
    wanted={(c,str(date.fromisoformat(d)-timedelta(days=i))) for c,d in cases for i in range(1,16)}
    wanted.update(('ETHUSDT',str(date.fromisoformat(d)+timedelta(days=i))) for c,d in cases for i in (0,5))
    daily={}
    funding={}
    for i in range(8):
        with (root/f'days{i}.csv').open() as f:
            for c,d,x,*_ in csv.reader(f):
                if (c,d) in wanted: daily[c,d]=float(x)
        with (root/f'extra{i}.jsonl').open() as f:
            for c,d,_,_,_,rates in map(json.loads,f):
                if (c,d) in cases:
                    funding[c,d]=[(60*h,r*mark) for h,_,r,mark in rates if h>0]
    assert len(cases)==len(funding)==549
    return cases,daily,funding

def run(root):
    cases,daily,funding=inputs(root)
    rows=[]
    for i in range(8):
        with gzip.open(f'raw{i}.gz','rt') as f:
            for coin,d,bars,eth,events,err in map(json.loads,f):
                r=cases.pop((coin,d))
                if err:
                    print(coin,d,err)
                    continue
                x,y=float(r['x']),float(r['y'])
                day=date.fromisoformat(d)
                assert day+timedelta(days=5)<date(2026,12,1)
                p=np.array([daily[coin,str(day-timedelta(days=j))] for j in range(15,0,-1)])
                dist=np.clip(2*np.std(p[1:]/p[:-1]-1,ddof=1),.08,.30)
                a=np.array(bars)
                assert a.shape==(7200,6) and np.isfinite(a).all()
                paths=exits(a,x,y,dist,float(r['oi'] or 'nan'),float(r['fundingBP'] or 'nan'))
                assert paths['fixed'][0]==(int(r['m'])+1 if r['m'] else 7200)
                if eth:
                    assert len(eth)==7200 and eth[0]==daily['ETHUSDT',d]
                    eth.append(daily['ETHUSDT',str(day+timedelta(days=5))])
                assert bool(eth)==(r['phase']=='up')
                depth=float(r['depth'] or 0)
                for rule,(t,price,why) in paths.items():
                    alt,hedge=weights(rule,depth,r['phase'])
                    ex,ey=(eth[0],eth[t]) if hedge else (1.,1.)
                    paid=sum(z for m,z in funding[coin,d] if m<=t)/x
                    epay=sum(rate*mark for m,_,rate,mark in events if 0<m<=t)/ex if hedge else 0
                    net,cost=result(x,price,alt,hedge,ex,ey,paid,epay)
                    if rule=='hold': assert abs(net-float(r['short']))<1e-6
                    if rule=='fixed': assert abs(100*paid-float(r['earned']))<1e-7
                    rows.append(dict(coin=coin,day=d,phase=r['phase'],rule=rule,why=why,t=t,
                        alt=alt,eth=hedge,net=net,cost=cost,dist=dist))
    assert not cases
    with open('ledger.csv','w') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        writer.writeheader()
        for row in rows:
            writer.writerow({k:round(v,9) if isinstance(v,float) else v for k,v in row.items()})

if __name__=='__main__': run(Path(sys.argv[1]))
