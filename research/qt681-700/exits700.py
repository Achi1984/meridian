"""Fixed QT680 execution, plus separate diagnosis of exit capacity."""
from pathlib import Path
import sys
import pandas as pd
sys.path.insert(0,str(Path('../qt661-680').resolve()))
from archives680 import collect
from replay680 import windows,fill

def orders():
    a=pd.read_csv('../btc281-290/short.csv',parse_dates=['start']).query('selected').copy()
    old=pd.read_csv('../qt661-680/ledger.csv',parse_dates=['start'])
    gaps=old[old.net.isna()]
    base=pd.read_csv('../btc271-280/signals.csv',parse_dates=['start'])
    audit=base.merge(gaps[['symbol','start','side']],validate='one_to_one')
    if len(audit)!=3 or not audit.selected.all():
        raise ValueError('old exits')
    return pd.concat([a,audit],ignore_index=True),gaps

def keys(d):
    for r in d.itertuples():
        s=r.symbol+'USDT'
        for t in (r.start,r.start+pd.Timedelta('120min')):
            yield f'daily/aggTrades/{s}/{s}-aggTrades-{t.date()}.zip'

def diag(b,qty,ms):
    if not qty:
        return None,None
    buys=b[~b.sell]
    reached=buys[buys.qty.cumsum()>=qty-1e-7]
    return (reached.index[0]-ms)/1000 if len(reached) else None,buys.loc[:ms+59999].qty.sum()/qty

def run():
    d,gaps=orders()
    if not d.side.eq(-1).all():
        raise ValueError('short only')
    files=collect(keys(d))
    tape=dict(windows(d,files))
    rows=[]
    for r in d.itertuples():
        t=r.start
        s=r.symbol
        u=t+pd.Timedelta('120min')
        a,b=tape[s,t],tape[s,u]
        ms=u.value//10**6
        f=fill(r,a.loc[:t.value//10**6+59999],b.loc[:ms+59999],b)
        q=f['entry']/f['price'] if f['entry'] else 0
        sec,capacity=diag(b,q,ms)
        if q and (sec is not None and sec<60)!=pd.notna(f['net']):
            raise ValueError((s,t,'exit'))
        rows.append(dict(symbol=s,start=t,fast=r.vol>=5,**f,exit_seconds=sec,capacity=capacity))
    a=pd.DataFrame(rows)
    check=['exit_share','late']
    ix=['symbol','start']
    audit=a[a.start.dt.year==2026]
    pd.testing.assert_frame_equal(audit.set_index(ix)[check].sort_index(),gaps.set_index(ix)[check].sort_index(),atol=1e-7,rtol=0.)
    a.to_csv('ledger.csv',index=False,float_format='%.14g')
    print(a.groupby('symbol').entry.agg(['size','sum']))

if __name__=='__main__':
    run()
