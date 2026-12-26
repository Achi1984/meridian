from long import *
def local(f):
 guard();return pd.read_csv(f+'.csv',float_precision='round_trip')
def table(f,q):
 guard();q.to_csv(f+'.csv',index=False)
e=read('events.csv')
l=local('ledger').merge(e,on=['b','id'],validate='m:1')
a=local('accounts')
d=local('delay')
p=local('paths')
f=local('tape')
assert len(a)==48 and len(p)==60006 and len(d)==61112
guard();j=d.query('lag==0').merge(pd.read_csv('../v44/events18.csv',float_precision='round_trip'),on='id',validate='1:1')
assert len(j)==15127
np.testing.assert_allclose(j.ret,j.L,atol=1e-14,rtol=0)
np.testing.assert_allclose(j.ret2,j.L2,atol=1e-14,rtol=0)
assert l.query('rule==1').yes.eq(1).all()
assert l.s.eq(1).all()
for r in a.itertuples():
 y=l[(l.b==r.b)&(l.c==r.c)&(l.lag==r.lag)&(l.rule==r.rule)]
 assert len(y)==r.n and abs(y.pnl.sum()-r.net)<1e-8
 if r.lag==0 and r.rule==1:
  u=p[(p.b==r.b)&(p.c==r.c)&(p['mode']=='Z')].iloc[0]
  assert abs(u.net-r.net)<1e-8 and abs(u.dd-r.dd)<1e-8
  z=f[(f.b==r.b)&(f.c==r.c)&(f['mode']=='Z')&(f.taken>0)].set_index('id')
  assert sorted(y.id)==sorted(z.index)
  np.testing.assert_allclose(y.pnl,z.loc[y.id].pnl,atol=1e-8,rtol=0)
l=l[l.rule==1].copy()
l['year']=l.day.str[:4]
l['week']=pd.to_datetime(l.day).dt.to_period('W').dt.start_time
rows=[]
for key,q in l.groupby(['lag','b','c','year','phase']):
 w=q.groupby('week').pnl.sum()
 nw=~q.week.isin(w[w>0].nlargest(5).index)
 nt=~q.index.isin(q[q.pnl>0].pnl.nlargest(10).index)
 rows.append([*key,len(q),q.day.max(),q.pnl.sum(),q[nw].pnl.sum(),q[nt].pnl.sum(),q[nw&nt].pnl.sum()])
table('years',pd.DataFrame(rows,columns='lag b c year phase n last net no5 no10 both'.split()))
r=[]
for (b,c),x in p[p['mode']=='F'].groupby(['b','c']):
 assert len(x)==10000
 for k in ('net','p3','both','dd'):
  y=x[k]
  r.append([b,c,k,y.mean(),y.median(),*y.quantile([.025,.975]),(y>0).mean(),(x.dd>=.15).mean()])
q=pd.DataFrame(r,columns='b c metric mean median lo hi positive drawdown15'.split())
table('random',q)
print(q[q.c==1].round(4))
g=f[f['mode']=='F'].merge(e,on=['id','b'])
g['year']=g.day.str[:4]
s=g.groupby(['c','year','phase'])[['taken','pnl']].sum().reset_index()
table('average',s)
print(s.query('phase==3 and c==1'))
