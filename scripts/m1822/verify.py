"""Recompute both corrected hits from daily rows and raw sampled week indices."""
from prepare import *
from inference import holm
def verify():
    f=read('panel.csv',parse_dates=['day'])
    t=read('tests.csv')
    g=f[f.b==1]
    ix=(g.day-pd.Timestamp('2024-01-01')).dt.days//7
    a=g.lead>0
    for name in ['S','S2']:
        cols=[]
        for flag in [a,~a]:
            v=g.loc[flag,name].groupby(ix[flag]).agg(['sum','size']).reindex(range(153),fill_value=0)
            cols.append(v.to_numpy())
        obs=g.loc[a,name].mean()-g.loc[~a,name].mean()
        rng=np.random.default_rng(1823)
        samples=[]
        for _ in range(50):
            guard()
            idx=(rng.integers(153,size=(2000,39,1))+np.arange(4))%153
            idx=idx.reshape(2000,-1)[:,:153]
            sums=[z[idx].sum(1) for z in cols]
            samples.append(sums[0][:,0]/sums[0][:,1]-sums[1][:,0]/sums[1][:,1])
        y=np.concatenate(samples)
        p=(1+np.sum(abs(y-obs)>=abs(obs)-1e-12))/100001
        r=t[(t.b==1)&(t.s==-1)&(t.test=='lead')&(t.c==len(name))].iloc[0]
        np.testing.assert_allclose([r.value,r.lo,r.hi,r.p],[obs,*np.percentile(y,[2.5,97.5]),p],atol=1e-12)
        print(name,p,r.holm)
    for n,b,c,target in [(1,None,1,'single'),(2,.1,.5,'mixed'),(3,.1,2/3,'cluster'),(4,.2,.75,'wave'),(4,.20001,.5,'cluster'),(5,.25,.4,'mixed'),(5,np.nan,1,'missing'),(2,.25,np.nan,'missing')]:
        assert classify(n,b,c)==target
    print('ok')
if __name__=='__main__':verify()
