from study29 import *
def main():
 a=data29();x=a[a.h==24]
 z=read('ledger.csv').query('lag==0 and rule==1 and c==1').merge(x,on=['b','id'])
 q=read('tape.csv').query("c==1 and mode=='F'").merge(x,on=['id','b'])
 z['taken']=1;q['how']=3
 u=pd.concat([z,q])
 rows=[]
 for (b,m),g in u.groupby(['b','how']):
  for field in ['year','phase','band','label','recovery']:
   for j,r in g.groupby(field):
    rows.append([b,m,field,j,r.taken.sum(),r.pnl.sum(),r.amt.sum()])
 save(pd.DataFrame(rows,columns='b how field key n net amt'.split()),'comparison')
 d=read('comparison.csv')
 print(d[d.field.isin(['year','label','recovery'])].pivot(index=['b','field','key'],columns='how',values='net').round(3))
 x=x.query('yes==1 and recovery').copy()
 print(x.groupby(['b','label']).agg(n=('id','size'),flat=('coinret',lambda v:(v==0).sum())))
 v=x.sort_values(['day','score','coin']).groupby('day').first()
 j=x.sort_values(['day','coinret','coin']).groupby('day').first()
 days=x.groupby('day').size();print('multiple',(days>1).sum(),'top changed',sum(v.id!=j.id))
 for b in (0,1):
  a1=x[x.b==b]
  print('crowded',b,a1.groupby('day').size().describe().round(2).to_dict())
 t=read('paths.csv')
 for b in (0,1):
  h=t[(t.b==b)&(t.c==1)&(t['mode']=='F')]
  ref=read('performance.csv').query('how==2 and b==@b and rule==1 and c==1 and lag==0').net.iloc[0]
  print(b,'percentile',(h.net<ref).mean())
 a=a[a.yes==1]
 y=[]
 for (b,h),g in a[a.recovery].groupby(['b','h']):
  for k in ['btc','eth','market','peer','score']:
   z=g[g[k].notna()]
   weak=z.score<0 if k=='score' else z.coinret<z[k]
   r=z[weak].groupby('day').R1.mean();s=z[~weak].groupby('day').R1.mean()
   j=r.index.intersection(s.index)
   y.append([b,h,k,len(z),weak.sum(),len(j),r.loc[j].mean(),s.loc[j].mean(),(r-s).mean()])
 save(pd.DataFrame(y,columns='b h reference n weak paired_days weak_R other_R diff'.split()),'benchmarks')
if __name__=='__main__':main()
