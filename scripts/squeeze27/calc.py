from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path
import math,csv,subprocess,concurrent.futures as cf,urllib.parse,io,zipfile,hashlib,threading,sys
import numpy as np,pandas as pd
def guard():
 if datetime.now(ZoneInfo('Europe/Vienna')).year>=2027:raise SystemExit(2)
def read(path):
 guard();return pd.read_csv(path,float_precision='round_trip')
stop=threading.Event()
def fetch(key):
 guard()
 i,c,d=key
 assert '2021-12-01'<=d<='2026-11-24'
 name=f'{c}-metrics-{d}.zip'
 fp=Path('../s18/data')/name
 guard()
 if fp.is_file():
  guard();b=fp.read_bytes()
 else:
  if stop.is_set():return None
  url='https://data.binance.vision/data/futures/um/daily/metrics/'+urllib.parse.quote(c+'/'+name)
  guard();p=subprocess.run(['curl','-Ls','--max-time','15','-w','%{http_code}',url],capture_output=True)
  code=p.stdout[-3:]
  if code==b'429':stop.set()
  if code!=b'200':return None
  b=p.stdout[:-3]
 if not zipfile.is_zipfile(io.BytesIO(b)):return None
 guard()
 with zipfile.ZipFile(io.BytesIO(b)) as z:
  guard();q=list(csv.DictReader(z.read(z.namelist()[0]).decode().splitlines()))
  vals=[]
  for t in [' 00:00:00',' 01:00:00']:
   w={float(r['sum_open_interest']) for r in q if r['create_time']==d+t and r['symbol']==c and r['sum_open_interest']}
   if len(w)!=1:return None
   v=w.pop()
   if not math.isfinite(v) or v<=0:return None
   vals.append(v)
  return [i,c,d,*vals,hashlib.sha256(b).hexdigest()]
def getdata():
 a=read('../audited25/ledger.csv').query('lag==0 and rule==1 and c==1')
 e=read('../audited25/events.csv')
 d=read('../audited25/delay.csv').query('lag==0')
 m=a.merge(e,on=['id','b'],validate='1:1').merge(d[['id','t','ret']],on='id',validate='1:1')
 assert len(m)==853 and np.allclose(m.pnl,m.ret*m.amt)
 return m
def collect(a):
 jobs=[(v.id,v.coin,v.day) for v in a.itertuples() if v.t>60]
 print(len(jobs),flush=True)
 guard()
 with cf.ThreadPoolExecutor(24) as pool,open('raw.csv','w') as f:
  w=csv.writer(f);w.writerow(['id','coin','day','oi0','oi60','sha256'])
  for j,x in enumerate(pool.map(fetch,jobs)):
   guard()
   if x:w.writerow(x)
   if j%100==0:print(j,flush=True);f.flush()
if __name__=='__main__' and '--fetch' in sys.argv:collect(getdata())
def make():
 m=getdata()
 guard();s=np.memmap('../audited25/series',mode='r',dtype='<f8',shape=(16568,2,7201))
 a=read('raw.csv')
 assert a.id.is_unique and a.sha256.str.fullmatch('[a-f0-9]{64}').all()
 y=m.merge(a,how='left',on=['id','coin','day'],validate='1:1')
 assert (y.oi0.notna().sum()==len(a)) and y.loc[y.oi0.notna(),'t'].gt(60).all()
 y['oi1']=y.oi60/y.oi0-1
 ok=y.t>60
 guard();y.loc[ok,'ret1']=s[y.loc[ok,'id'].to_numpy(),0,60]-1
 y['upcover']=np.where(y.oi1.notna(),((y.oi1<0)&(y.ret1>0)).astype(int),np.nan)
 y['year']=y.day.str[:4]
 guard();y[['id','oi1','upcover']].to_csv('data.csv',index=False)
 print(y.groupby('year').agg(n=('id','size'),price=('ret1','count'),oi=('oi1','count'),up=('upcover','sum')))
 print(y.groupby(['year','upcover']).pnl.agg(['sum','mean','count']))
 print(y.loc[y.oi1.isna(),['id','coin','day','t']].head(15))
 d=read('direct.csv')
 v=d.merge(y[['id','ret1','upcover','oi1','pnl']],on='id',validate='1:1')
 print(v.groupby('valid').size())
 print(v[v.valid].groupby(['upcover',v.n_buy.gt(0)]).size())
 print(v[v.n_buy.gt(0)][['year' if 'year' in v else 'day','coin','oi1','ret1','upcover','n_buy','notional','pnl']].round(5).to_string(index=False))
if __name__=='__main__':make()
