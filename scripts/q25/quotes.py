"""M18.25 historical, public Binance USD-M execution diagnostic."""
import io,subprocess,zipfile,threading,hashlib,concurrent.futures as cf
from datetime import datetime
from zoneinfo import ZoneInfo
import pandas as pd,numpy as np
import sys
def guard():
    if datetime.now(ZoneInfo("Europe/Vienna")).year>=2027:raise SystemExit(2)
def read(path):
    guard()
    return pd.read_csv(path,float_precision='round_trip')
def legs():
    q=read('../m1824/micro.csv')
    guard()
    prices=np.memmap('../v44/series', mode='r',dtype='<f8',shape=(16568,2,7201))
    records=[]
    for r in q.itertuples():
        guard()
        for k,m,rate in [('entry',0,1),('partial',r.Sj,.5),('exit',r.St,.5 if r.Sj<r.St else 1)]:
            if m>7200:continue
            t=pd.Timestamp(r.day,tz='UTC')+pd.Timedelta(minutes=m)
            assert '2021-12-01'<=str(t.date())<='2026-11-30'
            ref=r.open*(r.Sfill if k=='exit' else prices[r.id,0,m])
            records.append([r.id,r.b,r.band,r.c,str(t.date()),int(t.timestamp()*1000),k,rate*r.amt/r.open,ref,r.fee])
    return pd.DataFrame(records,columns='id b band coin day ms leg quantity reference fee'.split())
pause=threading.Event()
def fetch(key):
    c,d=key
    guard()
    assert c.isalnum() and '2021-12-01'<=d<='2026-11-30'
    if pause.is_set():return (0,'',None)
    url=f'https://data.binance.vision/data/futures/um/daily/aggTrades/{c}/{c}-aggTrades-{d}.zip'
    guard()
    res=subprocess.run(['curl','-Ls','--max-time','35','-w','%{http_code}',url],capture_output=True)
    s=int(res.stdout[-3:] or '0');b=res.stdout[:-3]
    if s==429:pause.set()
    if s!=200:return (s,'',None)
    guard()
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        guard()
        with z.open(z.namelist()[0]) as f:
            guard()
            x=pd.read_csv(f,usecols=[1,2,5,6],header=None,skiprows=0 if f.peek(1)[:1].isdigit() else 1)
    x.columns=['p','q','t','sell']
    assert x.sell.dtype==bool and x.t.is_monotonic_increasing
    return (s,hashlib.sha256(b).hexdigest(),x)
def do(job):
    key,q=job
    s,sha,x=fetch(key)
    out=[]
    for r in q.itertuples(index=False):
        guard()
        a=dict(**r._asdict(),status=s,sha=sha)
        out.append(a)
        if x is None:continue
        y=x[(x.t>=r.ms)&(x.t<r.ms+60000)&(x.sell==(r.leg=='entry'))]
        a['prints']=len(y)
        a['volume']=y.q.sum()
        if y.empty:continue
        w=y.q.cumsum()
        n=int(w.searchsorted(r.quantity))
        if n>=len(y):continue
        p=y.p.to_numpy()[:n+1];v=y.q.to_numpy(dtype=float)[:n+1].copy()
        v[-1]=r.quantity-v[:-1].sum()
        a.update(dt=int(y.t.iloc[n]-r.ms),vwap=np.dot(v,p)/r.quantity,worst=p.min() if r.leg=='entry' else p.max())
    return out
def run():
    q=legs()
    rows=[]
    with cf.ThreadPoolExecutor(18) as pool:
        for i,k in enumerate(cf.as_completed([pool.submit(do,j) for j in q.groupby(['coin','day'])])):
            guard()
            rows.extend(k.result())
            if i%20==0:print(i,pd.DataFrame(rows).status.value_counts().to_dict(),flush=True)
    guard()
    pd.DataFrame(rows).sort_values(['id','ms']).to_csv('fills.csv',index=False)
if __name__=='__main__' and '--fetch' in sys.argv:run()
