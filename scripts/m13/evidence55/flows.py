"""Reconcile frozen short cash flows from raw prints at the original model prices."""
import csv, gzip, io, json, math, sys
from pathlib import Path
from datetime import date,timedelta
from collections import defaultdict
import pandas as pd
import numpy as np
from independent.reference import split

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'guard50'))
from audit import reconstruct,verify


def ledger():
    payload=b''.join(p.read_bytes() for p in sorted((ROOT/'guard50').glob('fills.part*')))
    return [r for r in csv.DictReader(io.StringIO(payload.decode())) if r['scenario'] in ('normal','double')]


def flows(path,r):
    prices,stop,payments,squeeze,alarm=path
    n=int(r['minutes'])
    q=float(r['amount'])
    x=prices[0]
    end=max(x*1.1,prices[n-1],prices[n])/x if stop else prices[n]/x
    k=int(float(r['partial'])) if r['partial'] else None
    part=prices[k]/x if k else None
    pre=math.fsum(v for m,v in payments.items() if m<=(k or n))/x
    post=math.fsum(v for m,v in payments.items() if k and k<m<=n)/x
    avg=(part+end)/2 if k else end
    gross=q*(1-avg)
    turnover=q*(1+avg)
    fees=turnover*.0005
    slip=turnover*(int(r['bp'])-5)/10000
    carry=q*(pre+post/2)
    net=gross+carry-fees-slip
    np.testing.assert_allclose([net,carry,fees+slip],[float(r[i]) for i in ['net','funding','fees']],rtol=0,atol=1e-7)
    return dict(gross=gross,taker_model=fees,execution_model=slip,funding=carry,net=net), (pre,post,part,end)


def run():
    grouped=defaultdict(list)
    needed=set()
    for r in ledger():
        c,d=r['coin'],r['day']
        finish=date.fromisoformat(d)+timedelta(days=5)
        if not '2021-12-01'<=d or finish>=date(2026,12,1):
            raise ValueError('outside study')
        grouped[c,d].append(r)
        needed.update([(c,d),(c,str(finish))])
    daily,rates={},{}
    for i in range(8):
        with open(ROOT/f'days{i}.csv') as f:
            for c,d,x,*_ in csv.reader(f):
                if (c,d) in needed: daily[c,d]=float(x)
        with open(ROOT/f'extra{i}.jsonl') as f:
            for c,d,_,_,depth,raw in map(json.loads,f):
                if (c,d) in grouped: rates[c,d]=depth,raw
    cash,events=[],[]
    for i in range(8):
        with gzip.open(ROOT/f'seven/raw{i}.gz','rt') as f:
            for c,d,bars,_,_,err in map(json.loads,f):
                if (c,d) not in grouped: continue
                if err or len(bars)!=7200 or bars[0][0]!=daily[c,d]: raise ValueError(c)
                depth,raw=rates[c,d]
                path=reconstruct(bars,daily[c,str(date.fromisoformat(d)+timedelta(days=5))],raw)
                rows=grouped.pop((c,d))
                b,=[r for r in rows if r['mode']=='base' and r['scenario']=='normal']
                for r in rows:
                    verify(r,path,depth)
                    cf,(pre,post,part,end)=flows(path,r)
                    cash.append(dict(coin=c,day=d,mode=r['mode'],scenario=r['scenario'],**cf))
                    if r['mode']!='funding' or r['scenario']!='normal' or not part: continue
                    size=float(b['amount'])
                    scale=size/float(r['amount'])
                    price=cf['gross']*scale-(float(b['net'])+float(b['fees'])-float(b['funding']))
                    fee=float(b['fees'])-float(r['fees'])*scale
                    delta_f=cf['funding']*scale-float(b['funding'])
                    direct=cf['net']*scale-float(b['net'])
                    np.testing.assert_allclose([price,fee,delta_f,direct],split(size,.001,part,end,pre,pre+post),atol=1e-7,rtol=0)
                    events.append(dict(coin=c,day=d,partial_min=int(float(r['partial'])),exit_min=r['minutes'],
                        reason=r['reason'],base_size=size,carry_at_trigger_pct=100*pre,carry_later_pct=100*post,
                        partial_ratio=part,final_ratio=end,price_delta=price,fee_delta=fee,
                        funding_delta=delta_f,direct=direct,actual_delta=cf['net']-float(b['net'])))
    if grouped or len(events)!=16: raise ValueError('unmatched paths')
    e=pd.DataFrame(events).sort_values('direct')
    a=pd.DataFrame(cash)
    if a.duplicated(['mode','scenario','coin','day']).any(): raise ValueError('duplicate fill')
    sums=a.groupby(['mode','scenario']).sum(numeric_only=True)
    ref=pd.read_csv(ROOT/'guard50/results.csv').set_index(['mode','scenario']).loc[sums.index]
    np.testing.assert_allclose(sums.net,ref.net,atol=1e-7,rtol=0)
    if len(sums)!=10: raise ValueError('account coverage')
    sums['n']=a.groupby(['mode','scenario']).size()
    sums.to_csv(HERE/'cash.csv',float_format='%.9f')
    e.to_csv(HERE/'interventions.csv',index=False,float_format='%.9f')
    print(len(a),e[['price_delta','fee_delta','funding_delta','direct']].sum())
    print(e.groupby('reason').direct.agg(['count','sum']))


if __name__=='__main__':
    run()
