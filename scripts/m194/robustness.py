"""Exploratory checks beyond #2620. Dependent windows remain dependent."""
from algo import *
def check(root,out):
    guard()
    b,r,start=load(root)
    raw=candidates(b)
    sig=select(raw,*pressure(root))
    results=[]
    for c in (7,14):
        for label,s in [('base',raw),('pressure',sig)]:
            for a,z,period in [(start,END,'full'),(start,CUT,'older'),(CUT,END,'repeat')]:
                row,_=simulate(b,r,s,a,z,'long',c,f'{label}_{period}_{c}')
                results.append(row)
        eligible={i:v for i,v in sig.items() if i+16<len(b) and b[i]['volume']>0 and b[i+16]['volume']>0}
        row,_=simulate(b,r,eligible,START,1640995200000,'long',c,f'exPostExcludeZeroVolume2021_exFunding_{c}',price_only=True)
        results.append(row)
    save(out/'controls.csv',results)
    rng=np.random.default_rng(2620)
    n=(END-start)//(96*STEP)
    indexes=rng.integers(0,n,(20000,math.ceil(n/28)))
    checks=[]
    for window in (1,5,15,30,60):
        sel=select(raw,*pressure(root,window))
        for cost in (7,14):
            _,ts=simulate(b,r,sel,start,END,'long',cost,'diagnostic')
            day=np.zeros(n)
            for x in ts:day[(x['entry']-start)//86400000]+=x['net']
            cs=np.r_[0,np.cumsum(np.r_[day,day[:27]])]
            draws=(cs[indexes[:,:-1]+28]-cs[indexes[:,:-1]]).sum(axis=1)
            draws+=cs[indexes[:,-1]+(n-1)%28+1]-cs[indexes[:,-1]]
            p=(1+np.count_nonzero(abs(draws-sum(day))>=abs(sum(day))))/20001
            checks.append(dict(window=window,cost=cost,p=p))
    best=0
    for i,x in enumerate(sorted(checks,key=lambda x:x['p'])):
        best=max(best,min(1,x['p']*(len(checks)-i)))
        x['holm']=best
    save(out/'bootstrap.csv',checks)
if __name__=='__main__':check(*map(Path,sys.argv[1:]))
