from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path
import numpy as np,pandas as pd,math
from itertools import combinations
def check():
 if datetime.now(ZoneInfo('Europe/Vienna')).year>=2027:raise SystemExit(2)
def read(p,**kw):
 check();return pd.read_csv(p,float_precision='round_trip',**kw)
def base(p):return read('../audited25/'+p+'.csv')
def save(x,p):
 check();x.to_csv(p+'.csv',index=False)
def shap(a,b):
 y=[]
 for i in range(4):
  v=0
  for k in range(4):
   for switched in combinations([j for j in range(4) if j!=i],k):
    v+=math.prod(b[j] if j in switched else a[j] for j in range(4) if j!=i)*(b[i]-a[i])/(4*math.comb(3,k))
  y.append(v)
 assert abs(sum(y)-math.prod(b)+math.prod(a))<1e-8
 return y
features='supply breadth rotation dispersion logturn vol funding oi liq btc lead concurrent'.split()
def data():
 e=base('events')
 h=read('../v44/beta.csv').rename_axis('id').reset_index()
 h['logturn']=np.log(h.liq)
 for f in [h[['id','logturn','vol','btc']],read('../b25/eligibility.csv')[['id','lead']],*[read('../'+s+'26/data.csv') for s in ['market','fund','oi']]]:
  e=e.merge(f,on='id',validate='1:1')
 assert len(e)==15278 and (e.yes==(e.lead>0)).all()
 e['concurrent']=e.groupby('day').id.transform('size')
 e.day=pd.to_datetime(e.day)
 e['week']=e.day-pd.to_timedelta(e.day.dt.weekday,unit='D')
 e['month']=e.day.dt.to_period('M').dt.to_timestamp()
 return e
def cohorts(x,b,f):
 q=x[x.b==b].sort_values('day')
 idx=pd.to_datetime(base('weekly'+str(b)).week) if f=='week' else pd.date_range(['2021-12','2024-01'][b],['2023-12','2026-11'][b],freq='MS')
 out=q.groupby(f).agg(first=('day','min'),net=('pnl','sum'),n=('id','size'),amt=('amt','sum')).reindex(idx)
 out[['net','n','amt']]=out[['net','n','amt']].fillna(0.)
 out['sign']=np.sign(out.net)
 first=q[q.day==q.groupby(f).day.transform('min')]
 z=first.groupby(f)[features].mean()
 z=z.where(first.groupby(f)[features].count().eq(first.groupby(f).size(),axis=0))
 out=out.join(z)
 out['b']=b;out['freq']=f
 assert np.isclose(out.net.sum(),q.pnl.sum())
 return out.rename_axis('date').reset_index()
def main():
 e=data();l=base('ledger').merge(e,on=['id','b'],validate='m:1')
 old=base('results').query("seg=='all'").set_index(['b','c','lag','rule'])
 rows=[];dec=[];periods=[];ab=[]
 for (c,lag,rule),q in l.groupby(['c','lag','rule']):
  param=[]
  for b,g in q.groupby('b'):
   w=[109,153][b];net=g.pnl.sum();n=len(g);amt=g.amt.sum()
   assert np.isclose(net,old.loc[b,c,lag,rule].net)
   vals=[w,n/w,amt/n,net/amt];param.append(vals)
   rows.append([b,c,lag,rule,net,n,amt,*vals,net/w,g.pnl.mean(),(g.pnl>0).mean(),g.pnl[g.pnl>0].mean(),g.pnl[g.pnl<0].mean()])
   for f in ['week','month']:
    v=cohorts(g,b,f)
    if (c,lag,rule)==(1,0,1):
     if f=='week':np.testing.assert_allclose(v.net,base('weekly'+str(b)).c1_all_alpha,atol=1e-9)
     periods.append(v)
    for sign,group in v.groupby('sign'):
     ab.append([b,c,lag,rule,f,sign,len(group),group.net.sum(),group.net.mean(),group.n.mean()])
  dec.append([c,lag,rule,*shap(*param)])
 save(pd.DataFrame(rows,columns='b c lag rule net trades nominal weeks frequency mean_amt yield_net weekly per_trade win mean_win mean_loss'.split()),'accounts')
 save(pd.DataFrame(ab,columns='b c lag rule freq sign count net mean trades'.split()),'groups')
 save(pd.DataFrame(dec,columns='c lag rule duration frequency size yield_net'.split()),'decomposition')
 save(pd.concat(periods),'periods')
 a=e.query('yes==1').merge(base('delay').query('lag==0'),on='id',validate='1:1')
 z=l.query('c==1 and lag==0 and rule==1')
 a['accepted']=a.id.isin(z.id)
 rows=[]
 for b,u in a.groupby('b'):
  for field in ['band','phase','all']:
   for j,v in (u.groupby(field) if field!='all' else [(0,u)]):
    g=v[v.accepted];p=z[z.id.isin(g.id)]
    rows.append([b,field,j,len(v),len(g),v.day.nunique(),v.ret.mean(),v.groupby('day').ret.mean().mean(),g.ret.mean(),v[~v.accepted].ret.mean(),p.pnl.sum()/p.amt.sum(),p.pnl.sum(),p.amt.mean()])
 save(pd.DataFrame(rows,columns='b field key signals accepted days all_equal day_equal selected rejected weighted net mean_amt'.split()),'quality')
 print(read('quality.csv').query("field=='all'").to_string(index=False))
 save(z.groupby('b')[features].agg(['mean','count']).T.reset_index(),'coverage')
if __name__=='__main__':main()
