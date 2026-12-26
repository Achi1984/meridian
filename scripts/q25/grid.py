"""Quantity grid from preceding day, diagnostic only."""
from quotes import *
def prior(r):
    guard()
    d=str((pd.Timestamp(r.day)-pd.Timedelta(days=1)).date())
    code,sha,x=fetch((r.c,d))
    a=dict(id=r.id,prior=d,status=code,sha=sha)
    if x is None:return a
    start=pd.Timestamp(d,tz='UTC').value//1000000
    x=x[(x.t>=start)&(x.t<start+86400000)]
    if not len(x):return a
    qty=np.rint(x.q.values*1e8).astype('int64')
    step=np.gcd.reduce(qty)/1e8
    units=int(np.floor((r.amt/r.open)/step))
    a.update(n=len(x),min_print=x.q.min(),step=step,rounded=units*step*r.open,odd=units%2)
    return a
if __name__=='__main__':
    q=read('../m1824/micro.csv')
    with cf.ThreadPoolExecutor(8) as pool:
        a=pd.DataFrame(list(pool.map(prior,q.itertuples())))
    guard();a.to_csv('grid.csv',index=False)
    print(a.status.value_counts(),a.rounded.min(),a.odd.sum())
