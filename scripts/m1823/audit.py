"""Accounting checks. No new tests or filters."""
from prepare import *
from itertools import product
e=build()
l=read('ledger.csv')
v=read('all.csv')
t=read('tests.csv')
a=read('results.csv')
w=read('weights.csv')
d=read('diagnostics.csv')
for i in t.itertuples():
    if i.hedge==-1:
        x=d[d.b==i.b].groupby('yes')[i.test].mean()
        y=x[1]-x[0]
    elif i.test in ['day','signal']:
        x=w[(w.b==i.b)&(w.hedge==i.hedge)&(w.c==i.c)&(w.seg==i.seg)&(w.weight==i.test)].set_index('yes')
        y=x.net[1]-x.net[0]
    else:
        x=a[(a.b==i.b)&(a.hedge==i.hedge)&(a.c==i.c)&(a.seg==i.seg)].set_index('rule')
        y=(x.net[1]-(x.net[0] if i.test=='difference' else 0))/[109,153][i.b]
    assert abs(y-i.value)<1e-10
print('320 estimates verified')
guard()
raw=pd.read_pickle('../v44/data')
raw=raw.loc[raw.h==120,['id','St','Sj','Sh','Shc','Sc']].set_index('id')
guard()
z=np.memmap('anchor.bin',mode='r',dtype='<f8',shape=(1900,2,2,7201))
q=e.set_index('id').join(raw)
days=(pd.to_datetime(q.day)-pd.Timestamp('2021-12-01')).dt.days.values
k=q.St.astype(int).values;j=np.minimum(q.Sj.astype(int).values,k)
adjust=np.zeros(len(q))
def get(h,vv):return (z[days,h,vv,k]+z[days,h,vv,j])/2
guard()
full=read('../v44/beta.csv').loc[q.index]
for h in (0,1):
    anchor=get(h,0)-1;fin=get(h,1);fee=q[['btc_fee','eth_fee'][h]].values*(2+anchor)
    beta=q[['solo1','solo2'][h]].values
    adj=full[['b1','b2'][h]].values
    adjust+=adj*(anchor-fin)-abs(adj)*fee
    for c in [1,2]:
        expected=(q['S' if c==1 else 'S2'].values+beta*(anchor-fin)-abs(beta)*c*fee)/(1+abs(beta))
        y=v[(v.hedge==h+1)&(v.c==c)].set_index('id').loc[q.index]
        np.testing.assert_allclose(y.ret,expected,atol=1e-11)
np.testing.assert_allclose(q.S+adjust,q.Sh,atol=1e-11)
print('60,508 hedged rows verified plus original joint-beta check')
u=q.assign(start=pd.to_datetime(q.day))
u['end']=u.start+pd.to_timedelta(k,unit='m')
u['partial']=u.start+pd.to_timedelta(j,unit='m')
mask=lambda y:y.between('2024-10-28 20:00','2024-10-28 21:13')
print('possible conflicting exits', (mask(u.end)|mask(u.partial)).sum())
print('booked affected exits',l[l.id.isin(u[mask(u.end)|mask(u.partial)].index)].id.nunique())
print('negative beta counts',(q[['solo1','solo2']]<0).sum().to_dict())
rows=[]
for b,h,c in product([0,1],range(3),[1,2]):
    sub=l[(l.b==b)&(l.hedge==h)&(l.c==c)]
    for i in [0,1]:
        assert set(sub[sub.rule==i].id)==set(l[(l.b==b)&(l.hedge==0)&(l.c==1)&(l.rule==i)].id)
    x=sub.pivot(index='id',columns='rule',values='pnl')
    skipped=q.loc[x.index].yes==0
    removed=x[1].isna()&~skipped
    only=x[0].isna()
    shared=~(skipped|removed|only)
    assert x.loc[skipped,1].isna().all()
    z1=[-x.loc[skipped,0].sum(),-x.loc[removed,0].sum(),x.loc[only,1].sum(),(x.loc[shared,1]-x.loc[shared,0]).sum()]
    assert np.isclose(sum(z1),x[1].sum()-x[0].sum())
    rows.append([b,h,c,skipped.sum(),removed.sum(),only.sum(),shared.sum(),*z1,sum(z1)])
r=pd.DataFrame(rows,columns='b hedge c veto dropped new common excluded displaced added size delta'.split())
guard();r.to_csv('bridge.csv',index=False)
print(r.round(3).to_string(index=False))
