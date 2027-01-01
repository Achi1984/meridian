"""Combine frozen 2332 sources with minute results. No network."""
import csv,json,sys
from pathlib import Path
from datetime import date,timedelta

def payments(rates,x,minute):
    events=[r for r in rates if 0<=r[0]<=120]
    assert events[0][0]==0 and events[-1][0]==120
    paid=0
    for (prev,*_), (h,step,rate,mark) in zip(events,events[1:]):
        assert step in (1,2,4,8) and h-prev==step and mark>0
        if h*60<=minute:
            paid+=100*mark*rate/x
    return paid

def freeze(src):
    e={(r['coin'],r['day']):r for r in csv.DictReader((src/'events2329.csv').open())
       if r['age']=='60' and r['short']}
    rates={}
    paths={}
    for i in range(8):
        with (src/f'extra{i}.jsonl').open() as f:
            for c,d,_,_,_,v in map(json.loads,f):
                rates[c,d]=v
        with open(f'paths{i}.jsonl') as f:
            for c,d,hit,err in map(json.loads,f):
                assert (c,d) not in paths
                paths[c,d]=hit,err
    assert set(paths)==set(e) and len(e)==550
    rows=[]
    for c,d,x,y in csv.reader(open('input.csv')):
        assert date.fromisoformat(d)+timedelta(days=5)<date(2026,12,1)
        v=e[c,d]
        hit,err=paths[c,d]
        if hit:
            m,o,h,n=hit
            assert 0<=m<7200 and float(h)>=float(x)*1.10-1e-10
        else:
            m=o=h=n=''
        total=payments(rates[c,d],float(x),7200)
        earned=payments(rates[c,d],float(x),m+1) if hit else total
        assert abs(total-float(v['paid']))<1e-6
        row=dict(coin=c,day=d,x=x,y=y,m=m,o=o,h=h,n=n,error=err,
                 total=round(total,9),earned=round(earned,9))
        row.update({k:v[k] for k in ['short','volM','depth','phase','oi','fundingBP']})
        rows.append(row)
    for i in range(2):
        with open(f'cases{i}.csv','w') as f:
            w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
            w.writeheader()
            w.writerows(rows[i::2])

if __name__=='__main__': freeze(Path(sys.argv[1]))
