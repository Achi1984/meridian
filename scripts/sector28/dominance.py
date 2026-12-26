from datetime import datetime
from zoneinfo import ZoneInfo
from concurrent.futures import ThreadPoolExecutor
import pandas as pd,numpy as np,subprocess,hashlib,json
def guard():
 if datetime.now(ZoneInfo("Europe/Vienna")).year>=2027:raise SystemExit(2)
def fetch(job):
 a,b=job
 assert a>=pd.Timestamp('2021-11-29') and b<=pd.Timestamp('2026-11-23')
 url=f'https://api.coinmarketcap.com/data-api/v3/global-metrics/quotes/historical?timeStart={int(a.timestamp())}&timeEnd={int(b.timestamp())}&interval=1d'
 guard();p=subprocess.run(['curl','-Ls','--max-time','17','--retry','1','-w','%{http_code}',url],capture_output=True)
 print(a,b,p.stdout[-3:],flush=True)
 if p.stdout[-3:]!=b'200':return []
 raw=p.stdout[:-3];q=json.loads(raw)['data']['quotes'];out=[]
 for r in q:
  t=pd.Timestamp(r['timestamp']).tz_convert(None)
  assert a<=t<=b and t==t.normalize()
  d=r['btcDominance']/100
  assert 0<d<1
  out.append([t,d,hashlib.sha256(raw).hexdigest()])
 return out
if __name__=='__main__':
 guard();days=pd.read_csv('../audited25/events.csv',parse_dates=['day']).query('phase==3').day.drop_duplicates().sort_values()
 a=pd.date_range('2021-11-29','2026-11-23')
 with ThreadPoolExecutor(5) as pool:
  rows=[r for v in pool.map(fetch,[(a[i],a[min(i+299,len(a)-1)]) for i in range(0,len(a),300)]) for r in v]
 df=pd.DataFrame(rows,columns=['date','dominance','sha256'])
 assert df.date.is_unique
 guard();df.to_csv('observations.csv',index=False)
 s=df.set_index('date').dominance
 lo=s.reindex(days-pd.Timedelta('2d')).values;hi=s.reindex(days-pd.Timedelta('1d')).values
 f=pd.DataFrame({'day':days,'dom':hi,'domchange':hi-lo})
 guard();f.to_csv('dominance.csv',index=False)
 print(len(df),len(f),f.count())
