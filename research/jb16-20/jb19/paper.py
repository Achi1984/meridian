"""Reconcile frozen V12 extract. Inputs ECO156-160 zip and tape40 directory."""
import sys,json,zipfile,io,pandas as pd,numpy as np
from pathlib import Path
if not __debug__:raise SystemExit('assertions required')
z=zipfile.ZipFile(sys.argv[1])
def read(k):return json.loads(z.read(k))
d=pd.read_csv(io.BytesIO(z.read('trades150.csv')))
for m,k in [(120,'raw155/52287564082-1.json'),(240,'raw160/delta.json')]:
 t,=read(k)
 d.loc[len(d)]=dict(account='v12-algo-'+str(m),coin='ALGO',cluster='ALGO@'+str(t['at']),entry=t['at'],end=t['exit_time'],gross=t['gross'],fees=t['entry_fee']+t['exit_fee'],funding=t['funding'],net=t['net'],source=k)
assert d.end.max()<1798758000000 and (d.entry<d.end).all()
assert not d.duplicated(['account','cluster','end']).any()
assert (abs(d.gross-d.fees-d.funding-d.net)<1e-7).all()
out=[]
for k in sorted(z.namelist()):
 if not k.startswith('raw160/accounts/v12-'):continue
 a=read(k); name=Path(k).stem; g=d[d.account==name]
 assert len(g)==a['closed'] and abs(g.net.sum()-a['net'])<1e-7,(name,len(g),a['closed'],g.net.sum(),a['net'])
 out.append([name,len(g),g.net.sum(),g.net.sum()-g.fees.sum(),g.net.sum()-g.net.clip(lower=0).nlargest(1).sum(),g.net.sum()-g.net.clip(lower=0).nlargest(3).sum(),a.get('observed_until')])
print(len(out),len(d),d.net.sum())
pd.DataFrame(out,columns='account n realized double_fee ex1 ex3 observed_until'.split()).to_csv('v12.csv',index=False)
f=pd.concat([pd.read_csv(x,usecols=['trade_id','price','created_time']) for x in sorted(Path(sys.argv[2]).glob('ALGO-USDT-SWAP-trades-2026-12-2[1-6].zip'))]).sort_values(['created_time','trade_id'])
assert f.trade_id.is_unique and f.created_time.max()<1798758000000
v=[]
for i in d[d.account.str.startswith('v12-algo-')].itertuples():
 t,=[x for x in read(i.source) if x['action']=='exit' and x['at']==i.entry]
 assert t['exit_time']==i.end and abs((t['price']-t['entry'])*t['qty']-i.gross)<1e-7
 assert abs(t['net']-i.net)<1e-7
 for leg,time,px in [('entry',i.entry,t['entry']),('exit',i.end,t['price'])]:
  j=f.created_time.searchsorted(time)
  a=f.iloc[j] if j<len(f) and 0<=f.iloc[j].created_time-time<900000 else None
  v.append([i.account,leg,time,px,None if a is None else a.price,None if a is None else int(a.created_time-time),None if a is None else abs(a.price-px)<1e-9])
x=pd.DataFrame(v,columns='account leg time model first_trade lag_ms match'.split())
print(x.assign(match=x.match.astype('Int64')).groupby('account').match.agg(['size','count','sum']))
print(x[x.match==False].head())
x.to_csv('algo_marks.csv',index=False)
print('ALGO distinct starts',x[x.leg=='entry'].time.nunique())
