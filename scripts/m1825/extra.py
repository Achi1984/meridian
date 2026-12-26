from flags import *
import sys
sys.path.insert(0,'../q25')
from quotes import do,cf
r=read('rebooked.csv').query('c==1 and lag==0 and rule==1').merge(read('delay.csv').query('lag==0')[['id','fill']],on='id').merge(read('rates.csv'),on='id').merge(read('../v44/beta.csv').rename_axis('id').reset_index()[['id','open','band']],on='id')
guard();s=np.memmap('series',mode='r',dtype='<f8',shape=(16568,2,7201))
rows=[]
for x in r.itertuples():
 for key,m,w in [('entry',0,1),('partial',x.j,.5),('exit',x.t,.5 if x.j<x.t else 1)]:
  if m>x.t:continue
  t=pd.Timestamp(x.day,tz='UTC')+pd.Timedelta(minutes=m)
  guard();rows.append([x.id,x.b,x.band,x.coin,str(t.date()),int(t.timestamp()*1000),key,x.amt*w/x.open,x.open*(x.fill if key=='exit' else s[x.id,0,m]),x.fee])
z=pd.DataFrame(rows,columns='id b band coin day ms leg quantity reference fee'.split())
with cf.ThreadPoolExecutor(4) as pool:
 d=pd.DataFrame([y for g in pool.map(do,z.groupby(['coin','day'])) for y in g])
guard();d.to_csv('extra.csv',index=False)
print(d[['coin','day','leg','quantity','volume','reference','vwap']].round(5))
