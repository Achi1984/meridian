from collect import guard,days
import pandas as pd,numpy as np
def read(p,**kw):
 guard();return pd.read_csv(p,float_precision='round_trip',**kw)
e=read('../audited25/events.csv',usecols=['id','coin','b','day'])
assert e.id.is_unique and len(e)==15278 and e.day.between('2021-12-01','2026-11-24').all()
a=read('../m18oi/audit.csv').query('delay_min==0').rename(columns={'c':'coin'})
assert len(a)==4642 and a.id.is_unique and (a[['latest','prior']]>0).all().all()
for h in ('sha_latest','sha_prior'):assert a[h].str.fullmatch('[a-f0-9]{64}').all()
pairs=a.set_index('id')[['latest','prior']].to_dict('index')
assert len(a.merge(e,on=['id','coin','day']))==4642
s=read('supplement.csv')
assert s.date.between('2021-11-29','2026-11-23').all() and s.sha256.str.fullmatch('[a-f0-9]{64}').all()
d=s.set_index(['coin','date']).oi.to_dict()
assert len(s)==len(d) and (s.oi>0).all()
for row in e.to_dict('records'):
 if row['id'] not in pairs:
  k,m=days(row)
  if k in d and m in d:pairs[row['id']]={'latest':d[k],'prior':d[m]}
e['oi']=e.id.map({k:r['latest']/r['prior']-1 for k,r in pairs.items()})
l=read('../m18liq/liq.csv').query('complete==1')
assert len(l)==58 and l.day.is_unique and l.day.str.endswith('-03').all()
u=read('../m18liq/audit.csv').query("state=='ok'")
u['day']=(pd.to_datetime(u.day)+pd.Timedelta(days=2)).dt.strftime('%Y-%m-%d')
v=u.groupby('day')[['buy','sell']].sum().sum(axis=1)
np.testing.assert_allclose(v.loc[l.day],l.notional,rtol=1e-8)
e['liq']=e.day.map(l.set_index('day').notional)
sel=read('../audited25/ledger.csv',usecols=['id','rule','lag','c']).query('rule==1 and lag==0 and c==1')
print('all',len(e),e.oi.count(),e.liq.count(),e[e.liq.notna()].day.nunique())
for p in [e,e[e.id.isin(sel.id)]]:
 print(p.groupby('b').agg(n=('id','size'),oi=('oi','count'),liq=('liq','count')))
 print(p[p.liq.notna()].groupby('b').day.nunique())
guard();e[['id','oi','liq']].to_csv('data.csv',index=False)
