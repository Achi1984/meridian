from flags import *
import sys
def holm(p):
    ix=np.argsort(p)
    out=np.ones(len(ix));out[ix]=np.minimum(1,np.maximum.accumulate(np.asarray(p)[ix]*np.arange(len(ix),0,-1)))
    return out
def infer(f,b):
    mat=read('weekly%d.csv'%b,index_col=0)
    assert mat.index.is_unique and mat.index.is_monotonic_increasing
    assert list(mat.columns)==f.loc[f.b==b,'key'].tolist() and mat.shape==([109,153][b],168)
    mat=mat.values;n=len(mat);assert np.isfinite(mat).all()
    rng=np.random.default_rng(1824+b);N=100000
    obs=mat.mean(axis=0);sims=np.empty((N,168))
    for start in range(0,N,2000):
        guard()
        u=rng.integers(n,size=(2000,(n+3)//4,1))
        ix=((u+np.arange(4))%n).reshape(2000,-1)[:,:n]
        count=np.zeros((2000,n))
        np.add.at(count,(np.arange(2000)[:,None],ix),1)
        sims[start:start+2000]=(count@mat)/n
    rows=[]
    for i,v in enumerate(sims.T):
        active=np.count_nonzero(abs(mat[:,i])>1e-12)
        lo=hi=np.nan;p=1.
        if active>=10 and np.ptp(v)>1e-14:
            lo,hi=np.percentile(v,[2.5,97.5])
            p=(1+np.sum(abs(v-obs[i])>=abs(obs[i])-1e-12))/(1+len(v))
        rows.append([n,active,obs[i],lo,hi,p])
    return rows
if __name__=='__main__':
    f=read('meta.csv')
    assert len(f)==336 and f.b.is_monotonic_increasing
    t=pd.DataFrame([r for b in [0,1] for r in infer(f,b)],columns='weeks active value lo hi p'.split())
    t['holm']=holm(t.p)
    t=pd.concat([f,t],axis=1)
    np.testing.assert_allclose(t.mean1-t.mean0,t.value,atol=1e-10)
    if '--check' in sys.argv:
        pd.testing.assert_frame_equal(t,read('tests.csv'),check_exact=False,atol=1e-10,rtol=1e-10)
        print('336 verified')
    else:
        guard();t.to_csv('tests.csv',index=False)
        print(t.nsmallest(6,'p').round(6).to_string(index=False))
        print('Holm significant',(t.holm<.05).sum())
