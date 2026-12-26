"""Reclassify the unmodified M18.25 alpha short account one-minute exits, offline."""
from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path
import os,sys
import numpy as np,pandas as pd
sys.dont_write_bytecode=True
def guard():
    if datetime.now(ZoneInfo("Europe/Vienna")).year>=2027:raise SystemExit(2)
guard()
here=Path(__file__).absolute().parent
def read(p):
    guard();return pd.read_csv(here.parent/p,float_precision='round_trip')
def local(*args):
    raise FileNotFoundError("missing local archive")
def classify(a,d):
    op,hi,lo,cl=a.T
    hit=np.flatnonzero(-(hi[:-1]-1)<=-d+1e-13)
    t=int(hit[0])+1 if hit.size else len(op)-1
    j=7201
    reason='stop' if hit.size else 'time' if t==7200 else 'end'
    price=max(1+d,op[t-1],op[t]) if hit.size else op[t]
    take=np.flatnonzero(-(cl[:t]-1)>=d)
    if take.size and take[0]+2<t:
        j=int(take[0])+2
        best=np.minimum.accumulate(np.r_[op[j],lo[j:t-1]])
        level=np.minimum(1.,best+d)
        trail=np.flatnonzero(hi[j:t]>=level)
        if trail.size:
            k=int(trail[0]);t=j+k+1
            price=max(level[k],op[t-1],op[t]);reason='trail'
    return t,j,price,reason
def main():
    q=read('audited25/ledger.csv').query('lag==0 and c==1 and rule==1')
    for s in (read('audited25/events.csv'),read('audited25/delay.csv').query('lag==0'),read('audited25/rates.csv'),read('v44/beta.csv').rename_axis('id').reset_index()[['id','stop']]):
        q=q.merge(s,on='id',validate='1:1',suffixes=('','_r'))
    assert len(q)==853 and q.day.between('2021-12-01','2026-11-24').all()
    guard();patch=np.load(here.parent/'d25/final_paths.npz')
    guard();special={i:(a[:k+1],f[:k+1]) for i,a,f,k in zip(patch['id'],patch['a'],patch['f'],patch['end'])}
    guard();v=np.memmap(here.parent/'audited25/series',mode='r',dtype='<f8',shape=(16568,2,7201))
    guard();os.chdir(here.parent/'v44');sys.path.insert(0,str(here.parent/'v44'))
    guard();import engine
    engine.patch=engine.fetch=engine.api=local
    rows=[]
    for r in q.sort_values(['coin','day']).itertuples():
        guard()
        if r.id in special:a,f=special[r.id]
        else:
            _,a,f,_=engine.window(r.coin,pd.Timestamp(r.day))
            assert engine.dyn(a,-1,r.stop)==(r.t,r.j,r.fill)
        guard();assert np.array_equal(a[:,0],v[r.id,0,:len(a)]) and np.array_equal(f,v[r.id,1,:len(a)])
        t,j,price,why=classify(a,r.stop)
        assert (r.t,r.j,r.fill)==(t,j,price)
        half=int(j<t);h=.5*half
        amount=r.amt
        def piece(weight,ex,minute):
            gross=weight*amount*(1-ex)
            fund=weight*amount*f[minute]
            cost=weight*amount*r.fee*(1+ex)
            return gross+fund-cost,fund,cost,gross
        x=piece(h,a[j,0],j) if half else (0.,0.,0.,0.)
        y=piece(1-h,price,t)
        assert abs(r.pnl-x[0]-y[0])<1e-9
        rows.append([r.id,why,half,x[0],y[0],x[1]+y[1],t,j if half else None,x[2]+y[2],x[3]+y[3]])
    z=pd.DataFrame(rows,columns='id reason half partial_net rest_net fund t half_min cost gross'.split()).sort_values('id')
    z['half_min']=z.half_min.astype('Int64')
    guard();z.to_csv(here/'data.csv',index=False)
    m=q.merge(z,on='id');m['year']=m.day.str[:4]
    print(m.groupby(['year','reason'])[['pnl','half','partial_net','rest_net','fund']].agg({'pnl':['size','sum'],'half':'sum','partial_net':'sum','rest_net':'sum','fund':'sum'}).round(3))
    print(m.groupby('year')[['pnl','half','partial_net','rest_net','fund','cost','gross']].sum().round(4))
if __name__=='__main__':main()
