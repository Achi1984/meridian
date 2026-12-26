from calc import *
import gzip
def ask(r):
 guard()
 d,c=r.day,r.coin
 assert '2021-12-01'<=d<='2026-11-24' and d.endswith('-01') and c.isalnum()
 url=f"https://datasets.tardis.dev/v1/binance-futures/liquidations/{d.replace('-','/')}/{c}.csv.gz"
 guard();p=subprocess.run(['curl','-Ls','--max-time','20','-w','%{http_code}',url],capture_output=True)
 code=p.stdout[-3:].decode()
 ans=dict(id=r.id,coin=c,day=d,http=code,sha256='',valid=False,n_buy=None,notional=None)
 if code!='200':return ans
 b=p.stdout[:-3]
 if not b.startswith(b'\x1f\x8b'):return ans
 ans['sha256']=hashlib.sha256(b).hexdigest()
 start=int(pd.Timestamp(d,tz='UTC').timestamp()*1000000)
 end=start+3600000000
 n=0;total=0
 guard();z=list(csv.DictReader(io.StringIO(gzip.decompress(b).decode())))
 if not z:return ans
 for row in z:
  assert row['symbol']==c and row['exchange']=='binance-futures'
  if not (start<=int(row['timestamp'])<end and start<=int(row['local_timestamp'])<end):continue
  if row['side']=='buy':
   p=float(row['price']);v=float(row['amount'])
   if not (math.isfinite(p*v) and p>0 and v>0):return ans
   n+=1;total+=p*v
 ans.update(n_buy=n,notional=total,valid=True)
 return ans
if __name__=='__main__':
 guard();m=getdata()
 with cf.ThreadPoolExecutor(5) as pool:
  notes=pd.DataFrame(pool.map(ask,[r for r in m.itertuples() if r.day.endswith('-01') and r.t>60]))
 guard();notes.to_csv('direct.csv',index=False)
 print(len(notes),notes.valid.sum(),(notes.n_buy>0).sum())
