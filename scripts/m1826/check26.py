from analysis26 import *
import reference as ref
a=read('accounts.csv')
d=read('decomposition.csv')
for i in d.itertuples():
 q=a[(a.c==i.c)&(a.lag==i.lag)&(a.rule==i.rule)].sort_values('b')
 v=q[['weeks','frequency','mean_amt','yield_net']].values.tolist()
 np.testing.assert_allclose(ref.shapley(*v),[i.duration,i.frequency,i.size,i.yield_net],atol=1e-9)
x=read('contrasts.csv');y=read('legacy.csv')
np.testing.assert_allclose(ref.holm(x.p.tolist()),x.holm61,atol=1e-10)
np.testing.assert_allclose(ref.holm(x.p.tolist()+y.p.tolist()),np.r_[x.holm397,y.holm397],atol=1e-10)
l=base('ledger').query("c==1 and rule==1 and lag==0").merge(base('events'),on=['b','id'])
l.day=pd.to_datetime(l.day)
p=read('periods.csv')
for v in p.itertuples():
 d0=pd.Timestamp(v.date);d1=d0+(pd.Timedelta(days=7) if v.freq=='week' else pd.DateOffset(months=1))
 z=l.loc[(l.b==v.b)&(l.day>=d0)&(l.day<d1),'pnl']
 np.testing.assert_allclose(ref.cohort(z.tolist()),[v.net,v.n,v.sign],atol=1e-9)
print('checked',len(d),len(p),len(x)+len(y))
