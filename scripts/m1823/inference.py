from prepare import *
import sys
def holm(p):
    ix=np.argsort(p)
    out=np.ones(len(ix));out[ix]=np.minimum(1,np.maximum.accumulate(np.asarray(p)[ix]*np.arange(len(ix),0,-1)))
    return out
def infer(f,b):
    mat=read('weekly%d.csv'%b,index_col=0)
    assert mat.index.is_unique and mat.index.is_monotonic_increasing
    assert list(mat.columns)==[str(i)+'_'+str(j) for i in range(160) for j in range(4)]
    mat=mat.values
    n=len(mat);assert n==[109,153][b] and np.isfinite(mat).all()
    def diff(a):
        with np.errstate(divide='ignore',invalid='ignore'):
            return a[...,::4]/a[...,1::4]-a[...,2::4]/a[...,3::4]
    rng=np.random.default_rng(1823+b);N=100000
    z=mat.sum(axis=0);obs=diff(z);sims=np.empty((N,160))
    for start in range(0,N,2000):
        guard()
        u=rng.integers(n,size=(2000,(n+3)//4,1))
        ix=((u+np.arange(4))%n).reshape(2000,-1)[:,:n]
        count=np.zeros((2000,n))
        np.add.at(count,(np.arange(2000)[:,None],ix),1)
        sims[start:start+2000]=diff(count@mat)
    rows=[]
    for r in f[f.b==b].itertuples():
        i=r.i;v=sims[:,i];v=v[np.isfinite(v)]
        lo=hi=np.nan;p=1.
        if r.active>=10 and len(v)>=.99*N and np.ptp(v)>1e-14 and np.isfinite(obs[i]):
            lo,hi=np.percentile(v,[2.5,97.5])
            p=(1+np.sum(abs(v-obs[i])>=abs(obs[i])-1e-12))/(1+len(v))
        a,x,c,y=z[4*i:4*i+4]
        assert x==r.n1 and y==r.n0
        rows.append([a/x if x else np.nan,c/y if y else np.nan,obs[i],lo,hi,p])
    return rows
if __name__=='__main__':
    f=read('meta.csv')
    assert list(f.i)==list(range(160))*2 and f.b.is_monotonic_increasing
    t=pd.DataFrame([r for b in [0,1] for r in infer(f,b)],columns='mean1 mean0 value lo hi p'.split())
    t['holm']=holm(t.p)
    t=pd.concat([f,t],axis=1)
    if '--check' in sys.argv:
        pd.testing.assert_frame_equal(t,read('tests.csv'),check_exact=False,atol=1e-10,rtol=1e-10)
        print('320 verified')
    else:
        guard();t.to_csv('tests.csv',index=False)
        print(t.nsmallest(10,'p').round(6).to_string(index=False))
        print('Holm significant',(t.holm<.05).sum())
