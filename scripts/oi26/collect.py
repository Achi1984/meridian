from datetime import datetime,date,timedelta
from zoneinfo import ZoneInfo
from pathlib import Path
import math,csv,subprocess,concurrent.futures as cf,sys,urllib.parse,io,zipfile,hashlib,threading
def guard():
 if datetime.now(ZoneInfo('Europe/Vienna')).year>=2027:raise SystemExit(2)
def read(path):
 guard()
 with open(path) as f:return list(csv.DictReader(f))
stop=threading.Event()
def fetch(key):
 guard()
 c,d=key
 assert '2021-11-29'<=d<='2026-11-23'
 name=f'{c}-metrics-{d}.zip'
 fp=Path('../s18/data')/name
 guard()
 if fp.is_file():
  guard();b=fp.read_bytes()
 else:
  if stop.is_set():return None
  url='https://data.binance.vision/data/futures/um/daily/metrics/'+urllib.parse.quote(c+'/'+name)
  guard();p=subprocess.run(['curl','-Ls','--max-time','12','-w','%{http_code}',url],capture_output=True)
  code=p.stdout[-3:]
  if code==b'429':stop.set()
  if code!=b'200':return None
  b=p.stdout[:-3]
 if not zipfile.is_zipfile(io.BytesIO(b)):return None
 guard()
 with zipfile.ZipFile(io.BytesIO(b)) as z:
  guard();q=csv.DictReader(z.read(z.namelist()[0]).decode().splitlines())
  vals={float(i['sum_open_interest']) for i in q if i['create_time']==d+' 00:00:00' and i['symbol']==c and i['sum_open_interest']}
  if len(vals)!=1:return None
  v=vals.pop()
  if v>0 and math.isfinite(v):return [c,d,v,hashlib.sha256(b).hexdigest()]
def days(r):
 return [(r['coin'],(date.fromisoformat(r['day'])-timedelta(days=n)).isoformat()) for n in (1,2)]
if __name__=='__main__':
 ids={r['id'] for r in read('../m18oi/audit.csv') if r['delay_min']=='0'}
 selected={r['id'] for r in read('../audited25/ledger.csv') if (r['lag'],r['c'],r['rule'])==('0','1','1')}
 jobs=[k for r in read('../audited25/events.csv') if r['id'] in selected-ids for k in days(r)]
 print(len(jobs),flush=True)
 guard()
 with cf.ThreadPoolExecutor(18) as pool,open('supplement.csv','w') as f:
  w=csv.writer(f);w.writerow(['coin','date','oi','sha256'])
  for j,x in enumerate(pool.map(fetch,jobs)):
   guard()
   if x:w.writerow(x)
   if j%100==0:print(j,flush=True);f.flush()
