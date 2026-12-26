import sys
sys.path.insert(0,'../m1826')
from analysis26 import *
post='fall low_h under_h adverse bounce held_h giveback stop trail half fund upcover'.split()
def prices():
 check();return np.memmap('../audited25/series',mode='r',dtype='<f8',shape=(16568,2,7201))
def path(r,s):
 check();p=s[r.id,0,:r.t+1].copy();p[-1]=r.fill
 f=s[r.id,1,:r.t+1]
 u=r.amt*(1-p+f-r.fee*(1+p))
 if r.j<r.t:u[r.j:]=(u[r.j:]+u[r.j])/2
 assert abs(u[-1]-r.pnl)<1e-8
 return [1-p.min(),p.argmin()/60,(p[:-1]<1).sum()/60,p.max()-1,(p-np.minimum.accumulate(p)).max(),r.t/60,max(0,u.max())-u[-1],max(0,u.max()),p[-1],(p[-1]-p.min()),r.amt*(1-p.min())]
def build():
 l=base('ledger').query('lag==0 and c==1 and rule==1').merge(data(),on=['b','id'],validate='1:1')
 for z in [base('rates'),base('delay').query('lag==0')[['id','t','j','fill']],read('../exit27/data.csv')]:
  l=l.merge(z,on=['id','t'] if 't' in l and 't' in z else 'id',validate='1:1')
 assert len(l)==853
 l['year']=l.day.dt.year;l['monthkey']=l.day.dt.strftime('%Y-%m')
 l['stop']=(l.reason=='stop').astype(int);l['trail']=(l.reason=='trail').astype(int)
 s=prices()
 l[post[:7]+['peak','final','fromlow','potential']]=np.array([path(r,s) for r in l.itertuples()])
 l['win']=(l.pnl>0).astype(int);l['period']=l.year.clip(lower=2024)
 l['common']=l.day.dt.strftime('%m-%d')<='11-24'
 assert l.year.value_counts().loc[[2025,2026]].tolist()==[205,205]
 np.testing.assert_allclose(l.partial_net+l.rest_net,l.pnl,atol=1e-8)
 save(l,'paths')
def summaries(l):
 rows=[]
 for period,x in [('2021–24',l[l.year<2025])]+[(str(k),v) for k,v in l.groupby('year')]:
  for key in ['reason','half','win','phase','band','common','all']:
   for j,v in (x.groupby(key) if key!='all' else [(0,x)]):
    rows.append([period,key,j,len(v),v.pnl.sum(),v.pnl.mean(),v.win.mean(),v.amt.mean(),v.gross.sum(),v.fund.sum(),v.cost.sum(),v.partial_net.sum(),v.rest_net.sum(),v.peak.sum(),v.giveback.sum(),v.fall.mean(),v.adverse.mean(),v.bounce.mean(),v.held_h.mean()])
 save(pd.DataFrame(rows,columns='period field key n net mean win amt gross fund cost partial rest peak giveback fall adverse bounce held_h'.split()),'summary')
 groups=[]
 for (y,f),q in l.groupby(['period','win']):
  for col in features+post:
   z=q[col].dropna();groups.append([y,f,col,len(z),z.mean(),z.median()])
 save(pd.DataFrame(groups,columns='year_group win name n mean median'.split()),'bywin')
if __name__=='__main__':build()
