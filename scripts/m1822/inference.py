from prepare import *
from itertools import product
import sys
def holm(p):
    ix=np.argsort(p)
    out=np.ones(len(ix));out[ix]=np.minimum(1,np.maximum.accumulate(np.asarray(p)[ix]*np.arange(len(ix),0,-1)))
    return out

def matrix(q,b):
    weeks=pd.date_range(*[('2021-11-29','2023-12-25'),('2024-01-01','2026-11-30')][b],freq='W-MON')
    arrays=[];tests=[]
    for s,c,ph in product([-1,1],[1,2],range(4)):
        z=q[q.phase==ph] if ph else q
        idx=((z.day-weeks[0]).dt.days//7).to_numpy()
        assert idx.min()>=0 and idx.max()<len(weeks)
        def group(x):return np.bincount(idx,weights=np.asarray(x,float),minlength=len(weeks))
        col=('S' if s<0 else 'L')+('2' if c==2 else '')
        y=z[col];x=np.log2(z.N);m=z['size']
        def put(name,values,n1,n0,active):
            arrays.append(np.array(values).T);tests.append([b,s,c,ph,name,int(n1),int(n0),int(active)])
        n=group(x*0+1);w=(n>0).sum()
        put('slope',[group(x*y),group(x),group(y),n,group(x*x)],len(x),0,w)
        put('weights',[group(y),n,group(y*m),group(m),n],len(y),m.sum(),w)
        def contrast(name,a,d):
            left=group(a);right=group(d)
            put(name,[group(y*a),left,group(y*d),right,n],a.sum(),d.sum(),min((left>0).sum(),(right>0).sum()))
        contrast('crowded',z.N>3,z.N<=3)
        contrast('extreme',z.N>=10,z.N==1)
        for i,k in enumerate(['single','cluster','wave','pause'],1):
            delta=group(z[col+'_'+str(i)]-z[col+'_0'])
            ones=np.ones(len(weeks))
            put(k,[delta,ones,ones*0,ones,ones],len(weeks),0,(delta!=0).sum())
        if not ph:
            for k,signal in [('burst',z.N-z.prev6),('corr',z.paircorr-.70),('breadth',z.B-.5)]+[(k,z[k]) for k in ['speed','volume','rotation','funding','oi','liq','BTC','ETH','lead']]:
                contrast(k,signal>=0 if k=='corr' else signal>0,signal<0 if k=='corr' else signal<=0)
    return np.hstack(arrays),tests
def infer(q,b):
    mat,tests=matrix(q,b)
    slopes=np.array([i for i,t in enumerate(tests) if t[4]=='slope'])
    def stat(v):
        a,b1,c,d,e=[v[...,i::5] for i in range(5)]
        with np.errstate(divide='ignore',invalid='ignore'):
            ans=a/b1-c/d
            i=slopes;den=e[...,i]-b1[...,i]**2/d[...,i]
            ans[...,i]=np.where(den>1e-10,(a[...,i]-b1[...,i]*c[...,i]/d[...,i])/den,np.nan)
        return ans
    rng=np.random.default_rng(1822+b);n=len(mat);N=100000
    obs=stat(mat.sum(axis=0));sims=np.empty((N,len(tests)))
    for start in range(0,N,2000):
        guard()
        u=rng.integers(n,size=(2000,(n+3)//4,1))
        ix=((u+np.arange(4))%n).reshape(2000,-1)[:,:n]
        count=np.zeros((2000,n))
        np.add.at(count,(np.arange(2000)[:,None],ix),1)
        sims[start:start+2000]=stat(count@mat)
    for i,t in enumerate(tests):
        v=sims[:,i];v=v[np.isfinite(v)]
        lo=hi=np.nan;p=1.
        if t[-1]>=10 and len(v)>=.99*N and np.ptp(v)>1e-14 and np.isfinite(obs[i]):
            lo,hi=np.percentile(v,[2.5,97.5])
            p=(1+np.sum(abs(v-obs[i])>=abs(obs[i])-1e-12))/(1+len(v))
        t.extend([obs[i],lo,hi,p])
    return tests
if __name__=='__main__':
    f=read('panel.csv',parse_dates=['day'])
    assert len(f)==1465 and f.day.max()<=pd.Timestamp('2026-11-24')
    t=pd.DataFrame([r for b in [0,1] for r in infer(f[f.b==b],b)],columns='b s c phase test n1 n0 active value lo hi p'.split())
    assert len(t)==352
    t['holm']=holm(t.p)
    if '--check' in sys.argv:
        pd.testing.assert_frame_equal(t,read('tests.csv'),check_exact=False,atol=1e-10,rtol=1e-10)
        print('352 verified')
    else:
        guard();t.to_csv('tests.csv',index=False)
        print(t.nsmallest(6,'p').round(6).to_string(index=False))
        print('Holm significant',(t.holm<.05).sum())
