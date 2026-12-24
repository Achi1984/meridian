"""Separate scalar replay from archived snapshots, without importing portfolio code."""
import json,sys,math
from pathlib import Path
import pandas as pd

def replay(x):
    delay,bids,_=x['book']
    cash=250.
    qty=0.
    for p,n,*_ in bids:
        filled=min(float(n)*x['factor'],cash/float(p))
        qty+=filled
        cash-=filled*float(p)
        if cash<1e-8: break
    assert cash<1e-8
    entry=250/qty
    def cashflow(hour):
        return math.fsum(qty*price*rate for minute,ms,rate,price in x['rates']
                         if delay<minute*60000+ms<=hour*3600000)
    fee=.0007
    for hour,(opening,high,_,_) in enumerate(x['bars']):
        stop=min(1.1*entry,(275-250*fee+cashflow(hour))/qty/(1+fee))
        if high>=stop:
            px=max(entry if hour==0 else opening,stop)
            break
    else:
        hour,px=120,x['exit']
    return hour,250*(1-fee)-px*qty*(1+fee)+cashflow(hour)

def audit(folder):
    raw={}
    for i in range(8):
        with (folder/f'ok{i}.jsonl').open() as f:
            for x in map(json.loads,f):raw[x['coin']]=x
    z=pd.read_csv('same.csv').query("rule=='base'")
    for r in z.itertuples():
        t,net=replay(raw[r.coin])
        assert t==r.hour and abs(net-r.net)<1e-6,r.coin
    print(len(z),'independent hourly stop, funding and fill checks OK')

if __name__=='__main__':audit(Path(sys.argv[1]))
