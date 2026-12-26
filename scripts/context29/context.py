"""M18.29: historical USD-M context at T = entry minus one UTC day."""
from zoneinfo import ZoneInfo
from datetime import datetime
import numpy as np,pandas as pd,sys
from pathlib import Path
import hashlib,io,gzip
def guard():
 if datetime.now(ZoneInfo('Europe/Vienna')).year>=2027:raise SystemExit(2)
def read(p,**kw):
 guard();return pd.read_csv(p,float_precision='round_trip',**kw)
def save(x,p):
 guard();x.to_csv(p,index=False)
guard();sys.path.insert(0,'../fund26')
from funding import rates
H=(1,4,12,24,72)
def funding(q):
 rows=[]
 for t in q.sort_values(['coin','day']).itertuples():
  guard()
  end=t.day-pd.Timedelta('1d')
  v=int(end.timestamp()/60)
  months=sorted({str(end-pd.Timedelta('3d'))[:7],str(end)[:7]})
  arr=[rates(t.coin,m) for m in months]
  arr=[a for a in arr if a is not None and a.size]
  if not arr:continue
  r=np.concatenate(arr)
  r=r[(r[:,0]>=v-72*60-480)&(r[:,0]<=v)]
  if not len(r) or r[-1,0]!=v:continue
  ok=(np.diff(r[:,0])==r[1:,1]*60)&np.isin(r[1:,1],[1,2,4,8])&np.isfinite(r[1:,2])
  for h in H:
   i=np.searchsorted(r[:,0],v-h*60,side='right')-1
   if i>=0 and ok[i:].all():rows.append((t.id,h,r[i+1:,2].sum()))
 x=pd.DataFrame(rows,columns=['id','h','funding'])
 orig=read('../fund26/data.csv').dropna().merge(x[x.h==24],on='id',how='left')
 np.testing.assert_allclose(orig.funding_x,orig.funding_y,atol=1e-12)
 return x
def liquidation():
 rows=[]
 dates=read('../m18liq/liq.csv',parse_dates=['day']).query('complete==1')
 audits=read('../m18liq/audit.csv').set_index(['day','symbol'])
 for row in dates.itertuples():
  guard();end=row.day-pd.Timedelta('1d');begin=str(end-pd.Timedelta('1d'))[:10]
  assert begin.endswith('-01') and end<=pd.Timestamp('2026-11-23')
  amounts={h:[] for h in H if h<=24}
  for c in ('BTCUSDT','ETHUSDT'):
   guard();raw=Path('../m18liq/cache/'+begin+'-'+c+'.csv.gz').read_bytes()
   assert hashlib.sha256(raw).hexdigest()==audits.loc[(begin,c),'sha256']
   w=read(io.BytesIO(gzip.decompress(raw)))
   v=int(end.timestamp()*10**6)
   for h in amounts:
    u=v-h*3600000000
    z=w[w.timestamp.between(u,v-1)&w.local_timestamp.between(u,v-1)]
    if not z.empty:amounts[h].append((z.price*z.amount).sum())
  assert abs(sum(amounts[24])-row.notional)<.1
  for h,m in amounts.items():
   if len(m)==2:rows.append((row.day,h,sum(m)))
 return pd.DataFrame(rows,columns=['day','h','liq'])
def oi(q):
 z=read('../s18/audit_oi.csv',parse_dates=['prior_utc']).merge(q[['id','day']],on='id')
 z=z[z.prior_utc==z.day-pd.Timedelta('1d')-pd.to_timedelta(z.h,unit='h')].copy()
 z=z[(z['prior']>0)&(z.latest>0)].copy()
 z['oi']=z.latest/z.prior-1
 x=read('../oi26/data.csv')[['id','oi']].dropna().assign(h=24)
 return pd.concat([z[['id','h','oi']],x])
def main():
 a=read('../audited25/events.csv',parse_dates=['day'])
 assert len(a)==15278 and a.id.is_unique and a.day.between('2021-12-01','2026-11-24').all()
 q=a.merge(pd.DataFrame({'h':H}),how='cross')
 h=read('../h18/inputs.csv',parse_dates=['day'],usecols=['day','c','h','v0','v1']).rename(columns={'c':'coin'})
 q=q.merge(h,on=['coin','day','h'],how='left',validate='m:1')
 q['volume']=(q.v0/q.v1-1).where((q.v0>0)&(q.v1>0))
 print('Volume',q.groupby('h').volume.count(),flush=True)
 q=q.merge(oi(a),on=['id','h'],how='left',validate='1:1')
 print('OI',q.groupby('h').oi.count(),flush=True)
 q=q.merge(liquidation(),on=['day','h'],how='left',validate='m:1')
 print('liq',q.groupby('h').liq.count(),flush=True)
 q=q.merge(funding(a),on=['id','h'],how='left',validate='1:1')
 assert len(q)==15278*5 and not q.duplicated(['id','h']).any()
 x=q[['id','h','volume','funding','oi','liq']].sort_values(['id','h'])
 assert np.isfinite(x.fillna(0)).all().all()
 save(x,'data.csv')
 print(x.groupby('h').count())
 print(x[x.id.isin(a.query('yes==1').id)].groupby('h').count())
 print(x[x.id.isin(read('../audited25/ledger.csv').query('lag==0 and rule==1 and c==1').id)].groupby('h').count())
if __name__=='__main__':main()
