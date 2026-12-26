"""Exploratory paired/net contrasts. Calendar clusters preserve overlapping signals."""
from study import *
import numpy as np
def compare(out):
    guard()
    with (out/'signals.csv').open() as f:rows=list(csv.DictReader(f))
    t=np.array([int(x['signal']) for x in rows])
    blocks=(t-START)//(28*1440*M)
    n=int(blocks.max()+1)
    w=np.random.default_rng(2625).multinomial(n,[1/n]*n,20000)
    def series(k):return np.array([float(x[k]) for x in rows])
    def sample(y,mask):
        denom=w@np.bincount(blocks,weights=mask,minlength=n)
        return (w@np.bincount(blocks,weights=y*mask,minlength=n))/np.where(denom>0,denom,np.nan)
    profile=[]
    for group in ('all','executed','large','small','loss','blocked'):
        subset=[x for x in rows if group=='all' or x['group']==group or (group=='executed' and x['group']!='blocked')]
        for minute in range(1,6):
            v=[float(x['ret'+str(minute)])*100 for x in subset]
            profile.append(dict(group=group,minute=minute,n=len(v),positive=sum(x>0 for x in v),
                                 flat=v.count(0),median_pct=median(v),mean_pct=mean(v)))
    save(out/'profile.csv',profile)
    output=[]
    for lag in (5,6):
        y=series('net'+str(lag))
        for key in ('up','down','recover','upper','volume','volatile','fail','wait_minus_now'):
            paired=key=='wait_minus_now'
            a=np.array([True if paired else x[key]=='True' for x in rows])
            b=a if paired else ~a
            z=series('net0') if paired else y
            boot=sample(y,a)-sample(z,b)
            lo,hi=np.nanpercentile(boot,[2.5,97.5])
            def delta(m):return y[a&m].mean()-z[b&m].mean()
            output.append(dict(lag=lag,rule=key,n=int(a.sum()),win=int((y[a]>0).sum()),
                mean=y[a].mean(),control=z[b].mean(),diff=delta(t>0),low=lo,high=hi,
                early=delta(t<CUT),late=delta(t>=CUT),mfe_median=np.median(series('mfe')[a]),
                mae_median=np.median(series('mae')[a])))
    save(out/'contrast.csv',output)
    with (out/'journal.csv').open() as f:trades=list(csv.DictReader(f))
    annual=[]
    for i in range(54):
        for year in range(2022,2027):
            v=[float(x['net']) for x in trades if int(x['id'])==i and datetime.fromtimestamp(int(x['entry'])/1000,timezone.utc).year==year]
            annual.append(dict(id=i,year=year,n=len(v),net=round(sum(v),6)))
    save(out/'annual.csv',annual)
if __name__=='__main__':compare(Path(sys.argv[1]))
