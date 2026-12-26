from study27 import *
from infer26 import holm,weight,test
def draw(q,lo,hi,seed,win):
 idx=pd.date_range(lo,hi,freq='W-MON')
 assert q.week.isin(idx).all()
 def vals(z):
  g=z.groupby('week')[features+post+['pnl']]
  return g.sum().reindex(idx,fill_value=0).values,g.count().reindex(idx,fill_value=0).values
 if win:
  v1,n1=vals(q[q.pnl>0]);v0,n0=vals(q[q.pnl<0])
  v=np.hstack([v1,v0]);n=np.hstack([n1,n0])
 else:v,n=vals(q)
 def calc(w):
  d=w@n
  return np.divide(w@v,d,out=np.full_like(d,np.nan,dtype=float),where=d>0)
 return np.vstack([n.sum(axis=0),calc(np.ones(len(idx))),*map(calc,weight(len(idx),4,seed))])
def main():
 a=read('paths.csv',parse_dates=['week']).merge(read('../squeeze27/data.csv')[['id','upcover','oi1']],on='id',how='left',validate='1:1')
 assert len(a)==853
 summaries(a)
 save(a.groupby('period')[features+post].agg(['count','mean','median']).T.reset_index(),'descriptive')
 x=draw(a[a.year==2025],'2024-12-30','2025-12-29',182701,False)
 y=draw(a[a.year==2026],'2025-12-29','2026-11-23',182702,False)
 rows=[test('2025-2026',key,x[:,j],y[:,j]) for j,key in enumerate(features+post+['pnl'])]
 for q,lo,hi,seed,name in [(a[a.year>=2025],'2024-12-30','2026-11-23',182703,'win25_26'),(a[a.year<2025],'2021-11-29','2024-12-30',182704,'win21_24')]:
  u=draw(q,lo,hi,seed,True)
  rows.extend(test(name,key,u[:,j],u[:,25+j]) for j,key in enumerate(features+post))
 t=pd.DataFrame(rows,columns='contrast feature n1 n0 mean1 mean0 diff lo hi p'.split())
 old=pd.concat([read('../m1826/contrasts.csv')[['contrast','feature','p']],read('../m1826/legacy.csv')[['b','key','p']]])
 assert len(t)==73 and len(old)==397
 t['holm73']=holm(t.p);allp=holm(np.r_[t.p,old.p]);t['holm470']=allp[:73];old['holm470']=allp[73:]
 save(t,'tests');save(old,'legacy')
 print(t[:25].round(5).to_string(index=False))
 print(t[t.feature.isin(features)&(t.holm73<.05)].to_string(index=False))
if __name__=='__main__':main()
