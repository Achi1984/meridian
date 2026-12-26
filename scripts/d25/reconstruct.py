from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
import pandas as pd,numpy as np,zipfile,subprocess,io,urllib.parse,concurrent.futures as cf,hashlib
def check():
 if datetime.now(ZoneInfo("Europe/Vienna")).year>=2027:raise SystemExit(2)
def read(n,**kw):
 check();return pd.read_csv('../v44/'+n,**kw)
def get(c,d,k):
 check()
 assert '2021-11-01'<=d<='2026-11-30'
 monthly=k=='fundingRate'
 tag='monthly' if monthly else 'daily'
 key='fundingRate' if monthly else '1m'
 d=d[:7] if monthly else d
 fn=f'{c}-{k}-{d}.zip'
 rel=f'{k}/{c}/'+('' if monthly else '1m/')+f'{c}-{key}-{d}.zip'
 path='https://data.binance.vision/data/futures/um/'+tag+'/'+urllib.parse.quote(rel)
 f=Path('raw')/fn
 check()
 if not f.exists():
  check();p=subprocess.run(['curl','-Ls','--max-time','20','-w','%{http_code}',path],capture_output=True)
  if p.stdout[-3:]!=b'200' or not zipfile.is_zipfile(io.BytesIO(p.stdout[:-3])):return None
  check();f.write_bytes(p.stdout[:-3])
 check()
 with zipfile.ZipFile(f) as z:
  check();a=pd.read_csv(z.open(z.namelist()[0]),header=None,dtype=str)
  return a[a[0].str.isdigit()].astype(float)
def base():
 a=read('beta.csv',parse_dates=['day','last']).rename_axis('id').join(read('f.err',index_col='id'))
 a['near']=(a['last']-a.day).dt.days<5
 return a[(a.marketflag>=0)&~a.index.isin(read('events18.csv').id)]
breaks={1925:"2022-06-09",1950:"2022-06-10",3137:"2022-11-29",890:"2022-02-15",6382:"2024-05-14",6471:"2024-05-16",10063:"2025-03-27",12871:"2025-12-11"}
def fetch():
 check();Path('raw').mkdir(exist_ok=True)
 jobs={(r.c,breaks[i],k) for i,r in base().loc[list(breaks)].iterrows() for k in ("klines","markPriceKlines")}
 for r in base().itertuples():
  if r.near:
   for kind in ('klines','markPriceKlines'):jobs.add((r.c,str(r.last)[:10],kind))
  if pd.notna(r.why) and r.why.startswith('interval'):
   jobs.add((r.c,str(r.day)[:10],'fundingRate'))
 with cf.ThreadPoolExecutor(5) as pool:
  for t,x in zip(sorted(jobs),pool.map(lambda t:get(*t),sorted(jobs))):
   if x is None:print('miss',t,flush=True)
if __name__=='__main__':fetch()
def build():
 a=base();rows=[];data=[]
 for i,r in a.iterrows():
  c=r.c
  t=int(r.day.timestamp()/60);o=np.full((8641,4),np.nan);f=np.zeros(7201);rates=[]
  for m in sorted({str(r.day-pd.Timedelta('1d'))[:7],str(r.day+pd.Timedelta('5d'))[:7]}):
   check();p=Path(f'../v44/cache/{c}-{m}.npz')
   if not p.exists():continue
   check()
   with np.load(p) as z:
    ts=np.r_[z['t0'],z['t']].cumsum().astype(int);v=z['v'][z['i']]
    sl=(ts>=t-1440)&(ts<=t+7200);o[ts[sl]-t+1440]=v[sl]
    rates.extend(z['r'])
  end=7200;last_min='';last_open=last_close=last_mark=volume=0
  if r.near or i in breaks:
   d=str(r['last'])[:10] if r.near else breaks[i]
   k=get(c,d,'klines')
   if k is None:print('no k',i,c);continue
   v=k[(k[5]>0)&(k[8]>0)].iloc[-1]
   end=int(v[0]//60000)-t
   assert 0<end<7200
   last_min=str(pd.Timestamp(t+end,unit='m'));last_open=v[1];last_close=v[4];volume=v[7]
   np.testing.assert_allclose(o[1440+end],v[[1,2,3,4]].values,rtol=1e-8)
   check()
   if Path('raw/'+c+'-markPriceKlines-'+d+'.zip').exists():
    k=get(c,d,'markPriceKlines');k=k[k[0]==v[0]]
    if len(k):last_mark=k.iloc[0,4]
  if not np.all(np.isfinite(o[:1441+end])):print('holes',i,c,np.where(np.isnan(o[:1441+end,0]))[0][:5]);continue
  if abs(o[1440,0]/r.open-1)>1e-5:print('open',i,c,o[1440,0],r.open);continue
  rate_changes=[];prev=None;missing=False;n=0
  for u,g,fr,mk in rates:
   u=int(u)
   if u<=t:prev=(u,g);continue
   if u>t+end:break
   if prev is None:print('no prev',i);missing=True;break
   delta=(u-prev[0])/60
   if delta!=g:
    rate_changes.append(f'{pd.Timestamp(u,unit="m")} {int(prev[1])}>{int(g)}h elapsed={int(delta)}h')
   prev=(u,g)
   if not np.isfinite(mk):
    check();file=Path(f'../v44/patch/{c}-1h-{str(pd.Timestamp(u,unit="m"))[:10]}.zip')
    check()
    if file.exists():
     check()
     with zipfile.ZipFile(file) as z:
      check();m=pd.read_csv(z.open(z.namelist()[0]),header=None,dtype=str)
      m=m[m[0].str.isdigit()].astype(float);mk=m[m[0]//60000==u].iloc[0,1]
   if not np.isfinite(fr*mk):print('bad mark',i);missing=True;break
   f[u-t]=fr*mk/o[1440,0];n+=1
  if missing:continue
  f=f.cumsum();f[end+1:]=np.nan
  x=np.diff(np.log(o[:1440,0]));fee=.001+np.sqrt(max(0.,-np.cov(x[:-1],x[1:])[0,1]))+r.vol*np.sqrt(100/r.liq)
  norm=o[1440:]/o[1440,0];norm[end+1:]=np.nan
  data.append((i,norm,f,fee,end))
  rows.append([i,c,str(r.day)[:10],r.near,str(r.why).split()[0] if pd.notna(r.why) else 'unknown',end,last_min,last_open or None,last_close or None,last_mark or None,volume or None,n,f[end],'; '.join(rate_changes),t+end-prev[0],fee])
 df=pd.DataFrame(rows,columns='id coin day near flag end last_trade_min_utc last_open last_close last_mark_close last_turnover funding_count funding_total interval_anomaly minutes_since_last_funding fee'.split())
 print(len(data),df.groupby(['flag','near']).size(),df.minutes_since_last_funding.max())
 check();df.to_csv('reconstructed.csv',index=False)
 check();np.savez("new_paths.npz",**dict(zip(['id','a','f','fee','end'],map(np.asarray,zip(*data)))))
 check()
 if not Path("final_paths.npz").exists():
  check();buf=Path("new_paths.npz").read_bytes()
  check();Path("final_paths.npz").write_bytes(buf)
if __name__=='__main__':build()
def audit():
 check();df=pd.read_csv('reconstructed.csv')
 assert len(df)==151 and df.last_mark_close.count()==60
 out=[]
 for row in df.dropna(subset=['interval_anomaly']).itertuples():
  d=row.interval_anomaly[:10]
  c=row.coin
  m=d[:7]
  u=int(pd.Timestamp(row.interval_anomaly[:19]).timestamp()/60)
  z=get(c,d,'fundingRate')
  check()
  with np.load(f'../v44/cache/{c}-{m}.npz') as raw:r=raw['r']
  rates=z.to_numpy().copy();rates[:,0]//=60000
  np.testing.assert_allclose(rates,r[:,:3],rtol=0,atol=1e-12)
  j=np.where(r[:,0]==u)[0][0]
  assert j>0
  out.append([row.id,c,row.interval_anomaly,r[j-1,2],r[j,2],r[j,3],len(rates)])
 check();pd.DataFrame(out,columns='id coin anomaly previous_rate next_rate next_mark matched_month_records'.split()).to_csv('funding_audit.csv',index=False)
 check()
 with np.load('final_paths.npz') as a,np.load('new_paths.npz') as b:
  for key in a.files:np.testing.assert_equal(a[key],b[key])
if __name__=='__main__':audit()
