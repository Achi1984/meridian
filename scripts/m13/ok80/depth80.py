"""Reprice fixed historical short exits using prior asks. Never extrapolate depth."""
import json,gzip,math
from datetime import date
import numpy as np
import pandas as pd
from sim80 import ROOT,MODES,sweep
from books80 import OFFSETS

def walk(asks,qty):
    ref=sweep(asks,float(qty))
    total=0.; paid=0.
    for i,(px,sz) in enumerate(asks,1):
        if total+sz>=qty:
            paid+=px*(qty-total)
            result=paid/qty,i
            if ref is None or ref[1]!=i or not math.isclose(result[0],ref[0],rel_tol=1e-11):
                raise ValueError('independent level mismatch')
            return result
        total+=sz
        paid+=px*sz
    if ref is not None: raise ValueError('independent shortage mismatch')
    return None

def reduce_books():
    dataset=[]
    for i in range(16):
        with gzip.open(f'l2{i}.gz') as f: dataset.extend(map(json.loads,f))
    for j in range(0,len(dataset),50):
        with open(f'quotes{j//50:02}.jsonl','w') as f:
            for r in dataset[j:j+50]: print(json.dumps(r,separators=(',',':'),allow_nan=False),file=f)

def quotes():
    target=pd.read_csv(ROOT/'ok75/jobs.csv').query("venue=='OKX'")
    expected={(x.coin,x.day,x.minute,o) for x in target.itertuples() for o in OFFSETS}
    records={}
    for i in range(15):
        with open(f'quotes{i:02}.jsonl') as f:
            for r in map(json.loads,f):
                k=r['coin'],r['day'],r['minute'],r['offset_ms']
                expected.remove(k)
                if k[1]>'2026-11-25': raise ValueError('date')
                if r['error']: continue
                target_ms=(date.fromisoformat(k[1])-date(1970,1,1)).days*86400000+k[2]*60000+k[3]
                if not 0<target_ms-r['ts_ms']<=300000 or not 0<r['bid']<r['asks'][0][0]:
                    raise ValueError(k)
                records[k]=r['asks']
    if expected: raise ValueError('missing rows')
    return records

def run():
    data=quotes()
    a=pd.read_csv('trades.tmp').query("venue=='OKX' and bp==10")
    b=pd.read_csv('legs.tmp').query("venue=='OKX' and bp==10")
    out=[]
    for row in b.itertuples():
        for ms in OFFSETS:
            key=row.coin,row.day,row.minute,ms
            rec=dict(coin=row.coin,day=row.day,minute=row.minute,mode=row.mode,offset=ms,qty=row.units/row.step)
            asks=data.get(key)
            fill=walk(asks,rec['qty']) if asks else None
            if not fill:
                rec.update(status='shortage' if asks else 'missing')
            else:
                vwap,n=fill
                effective=max(vwap,row.price) if row.stop else vwap
                rec.update(status='ok',levels=n,best=asks[0][0],vwap=vwap,effective=effective,
                    impact=(vwap-asks[0][0])*row.units,
                    change=row.paid*1.001-effective*row.units*1.0005)
            out.append(rec)
    f=pd.DataFrame(out)
    f.to_csv('execution.tmp',index=False)
    group=['mode','offset']
    tr=f.groupby(group+['coin','day']).agg(valid=('levels','count'),legs=('minute','size'),
        change=('change','sum')).reset_index()
    tr=tr.merge(a[['coin','day','mode','net']],on=['coin','day','mode'],validate='many_to_one')
    tr['full']=tr.valid==tr.legs
    tr['repriced']=tr.net+tr.change
    common=tr.groupby(['coin','day']).full.transform('all')
    rows=[]
    for (m,o),g in f.groupby(group):
        matched=tr[(tr['mode']==m)&(tr.offset==o)&common]
        rows.append(dict(mode=m,ms=o,buys=len(g),missing=(g.status=='missing').sum(),
            shortage=(g.status=='shortage').sum(),multi=(g.levels>1).sum(),max_levels=g.levels.max(),
            impact=g.impact.sum(),matched=len(matched),model=matched.net.sum(),net=matched.repriced.sum()))
    df=pd.DataFrame(rows)
    df.to_csv('latency.csv',index=False,float_format='%.10f')
    print(df.round(5).to_string(index=False))
    z=tr[(tr['mode'].isin(['instant','bundle'])) & tr.full].pivot(index=['coin','day'],columns=['mode','offset'],values='repriced').dropna()
    if len(z)==0: raise ValueError('no common positions')
    result=pd.DataFrame([dict(offset=o,n=len(z),control=z['instant',o].sum(),bundle=z['bundle',o].sum(),
                    delta=(z['bundle',o]-z['instant',o]).sum()) for o in OFFSETS])
    result.to_csv('paired.csv',index=False)
    print(result)
    for m in MODES:
        f[(f['mode']==m)&(f.offset==0)].to_csv(m+'_fills.csv',index=False,float_format='%.10f')

if __name__=='__main__': run()
