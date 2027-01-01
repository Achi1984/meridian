"""SA21–25. Recreate SA11–15 independently. Model data, no out-of-sample observations.

A = RE134, B = RE81. Before each day's return, the fraction invested is w.
For net model return r and additional proportional charge c (in prior NAV units),
each daily return is w*r-c. The symmetric decomposition takes mean(w) times
delta(r), mean(r) times delta(w), and -delta(c). To reconcile cumulative net
USD, telescope products in both directions and average the two decompositions.
The annual USD columns refer to independently rebased 1000 USD year segments.

Best relative calendar slice maximizes the ratio of compounded wealth factors
A/B, earliest year in a tie. Includes partial edge years, identified by date.
Drop its daily returns for both arms and compound the rest without retraining,
resetting weights, or recomputing costs. This is sensitivity, not a trading path.
"""
from csv import DictReader, DictWriter
from datetime import date
from hashlib import sha256
from pathlib import Path
from statistics import stdev
from math import sqrt, isclose
import gzip

HASHES = {'daily.csv.gz':'2477a3cfa5f58cb9128e526746448cf2d659a8573cf24ec72157a0d06020b028',
          're_result.csv':'b7e5689e4071d3ff896296321d90c3c1ad88f659d2581f960645b2e62fce6b31'}


def path(ds, prices, fee):
    """Grow account and notional separately. Compute proportional cost by iteration."""
    invested, value = 0., 1000.
    past, out = [], {}
    for i in range(1,len(ds)):
        r = prices[i]/prices[i-1]-1
        switch = ds[i][:7]!=ds[i-1][:7] and len(past)>=63
        w = invested / value
        charge = 0.
        end = value + invested*r
        invested *= 1+r
        if switch or i==len(ds)-1:
            if i==len(ds)-1:
                target = 0.
            else:
                sd = stdev(past[-63:])*sqrt(252)
                target = min(1.,.05/sd) if sd else 1.
            for _ in range(10):
                charge = fee*abs((end-charge)*target-invested)
            end -= charge
            invested = target*end
        if out or switch:
            out[ds[i]] = (w,r,charge/value,end/value,end,charge)
        past.append(r)
        value=end
    return out


def attribution(a,b,days):
    n=len(days)
    suffix=[(1.,1.)]*(n+1)
    for i in reversed(range(n)):
        d=days[i]
        suffix[i]=(a[d][3]*suffix[i+1][0],b[d][3]*suffix[i+1][1])
    va=vb=1000.
    source=weight=fees=0.
    for i,d in enumerate(days):
        wa,ra,ca,fa,*_=a[d]
        wb,rb,cb,fb,*_=b[d]
        sa,sb=suffix[i+1]
        link=(va*sb+vb*sa)/2
        source+=link*(wa+wb)*(ra-rb)/2
        weight+=link*(ra+rb)*(wa-wb)/2
        fees+=link*(cb-ca)
        va*=fa
        vb*=fb
    if abs(source+weight+fees-(va-vb))>1.e-7:
        raise ValueError('attribution residual')
    return dict(start=days[0],end=days[-1],end134=va,end81=vb,gap_usd=va-vb,
                source_usd=source,weight_usd=weight,overlay_usd=fees)


def verify(p, ref):
    navs=[x[4] for x in p.values()]
    days=list(p)
    yrs=(date.fromisoformat(days[-1])-date.fromisoformat(days[0])).days/365.2425
    high=1000.
    dd=0.
    for nav in navs:
        high=max(high,nav)
        dd=max(dd,1-nav/high)
    if days[0]!=ref['start'] or days[-1]!=ref['end']:
        raise ValueError('dates')
    for field,v in dict(end_usd=navs[-1],overlay_cost_usd=sum(x[5] for x in p.values()),
                        cagr_pct=100*((navs[-1]/1000)**(1/yrs)-1),dd_pct=100*dd,
                        vol_pct=100*sqrt(252)*stdev(x[3]-1 for x in list(p.values())[1:])).items():
        if not isclose(v,float(ref[field]),rel_tol=0,abs_tol=5.1e-9):
            raise ValueError((field,v,ref[field]))


def report():
    for name,h in HASHES.items():
        if sha256(Path(name).read_bytes()).hexdigest()!=h:
            raise ValueError(name)
    with gzip.open('daily.csv.gz','rt') as f:
        rows=list(DictReader(f))
    with open('re_result.csv') as f:
        reference=list(DictReader(f))
    summary,annual=[],[]
    def key(r):
        return r['era'],r['cost'],r['lag']
    for case in sorted(set(map(key,rows))):
        attrs=dict(zip(('era','cost','lag'),case))
        data=[r for r in rows if key(r)==case]
        dates=[r['date'] for r in data]
        if dates!=sorted(set(dates)):
            raise ValueError('dates')
        fee={'base':.001,'stress':.0025}[case[1]]
        models={}
        for name in ['RE134','RE81']:
            models[name]=path(dates,[float(r[name]) for r in data],fee)
            ref,=[r for r in reference if key(r)==case and r['model']==name]
            verify(models[name],ref)
        a,b=models.values()
        days=list(a)
        slices=[dict(**attrs,year=y,**attribution(a,b,[d for d in days if d[:4]==y]))
                for y in sorted(set(d[:4] for d in days))]
        best=max(slices,key=lambda r:r['end134']/r['end81'])['year']
        annual.extend(slices)
        removed=[d for d in days if d[:4]!=best]
        left=attribution(a,b,removed)
        summary.append(dict(**attrs,**attribution(a,b,days),positive_slices=sum(r['gap_usd']>0 for r in slices),
                            slices=len(slices),omit=best,rest134=left['end134'],rest81=left['end81'],
                            rest_gap_usd=left['gap_usd']))
    return summary,annual


if __name__=='__main__':
    for name,rows in zip(('attribution.csv','years.csv'),report()):
        with open(name,'w',newline='') as f:
            writer=DictWriter(f,fieldnames=rows[0],lineterminator='\n')
            writer.writeheader()
            for row in rows:
                writer.writerow({k:round(v,8) if isinstance(v,float) else v for k,v in row.items()})
