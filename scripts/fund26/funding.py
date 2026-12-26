"""M18.26 · Historical funding published before the entry day, no interpolation."""
from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path
from functools import lru_cache
import numpy as np
import pandas as pd

def guard():
    if datetime.now(ZoneInfo("Europe/Vienna")).year >= 2027:
        raise SystemExit(2)

@lru_cache(maxsize=256)
def rates(coin, month):
    guard()
    assert "2021-11" <= month <= "2026-11" and coin.isalnum()
    p=Path('../v44/cache')/f'{coin}-{month}.npz'
    if not p.exists():
        return None
    guard()
    with np.load(p) as z:
        guard()
        return z['r'][:,:3]

def before(coin,day):
    lo,hi=day-pd.Timedelta('2d'),day-pd.Timedelta('1d')
    u,v=int(lo.timestamp()/60),int(hi.timestamp()/60)
    arrays=[rates(coin,m) for m in sorted({str(lo)[:7],str(hi)[:7]})]
    if any(a is None for a in arrays):
        return np.nan,'missing_month'
    r=np.vstack(arrays)
    r=r[(r[:,0]>=u)&(r[:,0]<=v)]
    if not len(r) or r[0,0]!=u or r[-1,0]!=v:
        return np.nan,'edge'
    if not (np.isin(r[1:,1],[1,2,4,8]).all() and (np.diff(r[:,0])==r[1:,1]*60).all()):
        return np.nan,'interval'
    if not np.isfinite(r[1:,2]).all():
        return np.nan,'rate'
    return r[1:,2].sum(),'ok'

if __name__=='__main__':
    guard()
    q=pd.read_csv('../audited25/events.csv',parse_dates=['day'])
    assert len(q)==15278 and q.id.is_unique and q.day.between('2021-12-01','2026-11-24').all()
    q=q.sort_values(['coin','day'])
    q['funding'],q['reason']=zip(*(before(i.coin,i.day) for i in q.itertuples()))
    q=q.sort_values('id')
    guard()
    q[['id','funding']].to_csv('data.csv',index=False)
    print(q.groupby(['b','reason']).yes.agg(['size','sum']))
    print(q.groupby('b').funding.mean())
    guard()
    x=pd.read_csv('../audited25/ledger.csv').query('lag==0 and c==1 and rule==1')
    print(x.merge(q,on=['id','b'],validate='1:1').groupby(['b','reason']).pnl.agg(['size','sum']))
