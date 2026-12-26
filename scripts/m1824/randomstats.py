from flags import *
x=read('paths.csv')
assert len(x)==120012
out=[]
for (b,c),g in x.groupby(['b','c']):
 for metric in ['net','no5','no10','both','dd','r0','r1','r2','r3','p1','p2','p3']:
  q=g.pivot(index='run',columns='mode',values=metric)
  assert len(q)==10000 and q[['R','F']].notna().all().all()
  for typ,fix,y in [('base',q.A[0],q.R),('candidate',q.Z[0],q.F),('delta',q.Z[0]-q.A[0],q.F-q.R)]:
   out.append([b,c,metric,typ,fix,y.mean(),y.std(),*y.quantile([.025,.5,.975]),(y>0).mean(),(y<fix).mean()])
r=pd.DataFrame(out,columns='b c metric kind alpha avg std lo median hi positive belowA'.split())
guard();r.to_csv('random.csv',index=False)
print(r.query("metric in ['net','both'] and kind!='base'").round(3).to_string(index=False))
print(r.query("metric in ['r0','r1','r2','r3'] and kind=='delta' and c==1").round(3).to_string(index=False))
