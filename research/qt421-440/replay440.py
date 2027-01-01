"""Frozen OKX observations. Never trade at the retrospective model timestamp."""
from pathlib import Path
import json,sys
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'btc151-160'))
from passive160 import passive,net,paired

IDS={'ALGO-120':'algo-120/V12.61','ALGO-240':'algo-240/V12.67','WLD':'wld-breakout-forward/baseline'}

def bar(data,name,stamp):
    t=(int(stamp)//60000+1)*60000
    r=data[('WLD' if name=='WLD' else 'ALGO')+':'+str(t)]
    o,h,l,c,v=map(float,r[1:6])
    if int(r[0])!=t or r[-1]!='1' or not (v>0 and 0<l<=min(o,c)<=max(o,c)<=h):
        raise ValueError(t)
    return t,o,l,h


def run(ref=None,fillref=None):
    data=json.loads(Path('candles.json').read_text())
    late=json.loads(Path('receipt.json').read_text())
    legs=pd.read_csv(ROOT/'qt41-60/legs.csv')
    exits=pd.read_csv(ROOT/'qt41-60/exits.csv')
    rows,excluded=[],[]
    for (name,start),g in legs.groupby(['strategy','start']):
        if list(g.leg)==['open']:
            continue
        a,=g[g.leg=='entry'].itertuples()
        b,=g[g.leg=='exit'].itertuples()
        if a.side!=-b.side or len(g)!=2:
            raise ValueError(start)
        x,=exits[(exits.strategy_id==IDS[name])&(exits.exit_ms==b.model)].itertuples()
        end,close,_,_=bar(data,name,b.observed_or_log)
        fee,tick,size=(13,.0001,100) if name=='WLD' else (7,.00001,1000)
        for clock in (['observed','receipt'] if name=='WLD' else ['observed']):
            t,o,l,h=bar(late,name,a.receipt_or_log) if clock=='receipt' else bar(data,name,a.observed_or_log)
            if (clock=='observed' and o!=a.minute_open) or close!=b.minute_open:
                raise ValueError('TS61 mismatch')
            if t>=end:
                excluded.append(dict(name=name,clock=clock,start=start,entry=t,end=end))
                continue
            args=(a.side,o,l,h,tick)
            limit=passive(*args)
            if fillref and limit!=fillref(*args):
                raise ValueError('fill mismatch')
            for scale in (1,2):
                def pnl(price,bp):
                    args=(a.side,price,close,size,x.funding_paid,bp*scale,fee*scale)
                    y=net(*args)
                    if ref and abs(ref(*args)-y)>1e-9:
                        raise ValueError('pnl mismatch')
                    return y
                rows.append(dict(name=name,clock=clock,scale=scale,start=start,entry=t,end=end,
                     side=a.side,size=size,open=o,limit=limit,close=close,filled=int(limit is not None),
                     funding=x.funding_paid,taker=pnl(o,fee),same_fee=pnl(limit,fee) if limit else 0,
                     maker=pnl(limit,2) if limit else 0))
    df=pd.DataFrame(rows)
    totals=[]
    for (name,clock,scale),g in df.groupby(['name','clock','scale']):
        if (g.entry<g.end.shift()).any():
            raise ValueError('overlap')
        totals.append(dict(name=name,clock=clock,scale=scale,**paired(g)))
    common=[]
    for scale,block in df[df.name=="WLD"].groupby("scale"):
        ids=set(block[block.clock=="receipt"].start) & set(block[block.clock=="observed"].start)
        for clock,g in block[block.start.isin(ids)].groupby("clock"):
            common.append(dict(scale=scale,clock=clock,**paired(g)))
    if not ref:
        pd.DataFrame(common).to_csv("common.csv",index=False,float_format="%.10g")
        pd.DataFrame(excluded).to_csv('excluded.csv',index=False)
        df.to_csv('ledger.csv',index=False,float_format='%.12g')
        pd.DataFrame(totals).to_csv('summary.csv',index=False,float_format='%.10g')

if __name__=='__main__':
    run()
