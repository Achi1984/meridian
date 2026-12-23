"""Compile pre-entry weights from cached #2311, #2307 inputs."""
from datetime import date
import csv,gzip,json,sys
from pathlib import Path
from statistics import variance,mean
from fetch import monday,DAY


def prepare(root):
    series={}
    for i in range(8):
        with (root/f'days{i}.csv').open() as f:
            for c,day,o,z,v in csv.reader(f):
                if day!='missing':
                    series[c,date.fromisoformat(day)]=float(o),float(z)
    windows={}
    for i in range(8):
        with gzip.open(root/f'legs{i}.gz','rt') as f:
            for d,c,q,p,t,oi in map(json.loads,f):
                windows[d,c]=t,oi
    with (root/'plan.csv').open() as f,open('signals.csv','w') as out:
        w=csv.writer(out,lineterminator='\n')
        w.writerow('day block rank coin distance selected risks btc_weight weekend'.split())
        for r in csv.DictReader(f):
            d=date.fromisoformat(r['day'])
            if not monday(d) or int(r['rank'])>3:
                continue
            c=r['coin']
            rates,oi=windows[r['day'],c]
            prior=[x for h,_,x in rates if -32<=h<-24]
            known=bool(prior and all(oi) and r['dom'])
            selected=known and prior[-1]>=0 and oi[1]>oi[0] and r['dom']=='1'
            risk=(int(oi[1]/oi[0]-1>=.1)+int(prior[-1]<0)+sum(int(r[x]) for x in ('illiquid','accel','volume'))) if known else ''
            def daily(sym):
                return [z/o-1 for i in range(8,1,-1) for o,z in [series[sym,d-i*DAY]]]
            def var(sym):
                return variance(a-b for a,b in zip(daily(c),daily(sym)))
            vb,ve=var('BTCUSDT'),var('ETHUSDT')
            weight=ve/(vb+ve) if vb+ve else .5
            weekend=series[c,d-DAY][0]/series[c,d-3*DAY][0]-1 if (c,d-DAY) in series else ''
            w.writerow([d,r['block'],r['rank'],c,r['distance'],int(selected),risk,weight,weekend])
            if r['rank']=='1':
                for sym in ['BTCUSDT','ETHUSDT']:
                    w.writerow([d,r['block'],0,sym,'','','','',series[sym,d-DAY][0]/series[sym,d-3*DAY][0]-1])

if __name__=='__main__':
    prepare(Path(sys.argv[1]))
