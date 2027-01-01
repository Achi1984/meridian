"""One fixed budget across simultaneous legs and any subsequent reversal."""
from pathlib import Path
from math import fsum,isfinite,prod
import pandas as pd
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'qt261-280'))
from wallet import weight


def mean(x):
    if len(x)!=3 or any(not isfinite(y) or y< -1 for y in x):
        raise ValueError('leg')
    return fsum(x)/3


def combine(x,y):
    a=mean(x)
    left=1+min(a,0)
    return left,a+left*mean(y)


def grid(frame):
    if frame.duplicated(['date','tag']).any():
        raise ValueError('duplicate')
    dates=sorted(frame.date.unique())
    if (pd.Series(pd.to_datetime(dates)).diff().dropna().dt.days<4).any():
        raise ValueError('overlap')
    for day,z in frame.groupby('date'):
        h=z[z.tag=='hold'].iloc[0]
        if h.inside not in (0,1) or set(z.tag)!=({'hold','counter','cut','bottom'} if h.inside else {'hold'}):
            raise ValueError('coverage')
        if not (z.inside==h.inside).all() or not (z[z.tag!='bottom'].names==h.names).all():
            raise ValueError('basket')
        d={}
        for r in z.itertuples():
            if r.side!=h.side*(-1 if r.tag in ('bottom','counter') else 1):
                raise ValueError('direction')
            d[r.tag]=[r.a,r.b,r.c]
            mean(d[r.tag])
        yield day,d


def account(events,arm,lev,bp,ref=None):
    cap=.03/lev
    prior=[]
    fixed=nav=high=peak=1000.
    dd=fdd=0.
    rows=[]
    for day,d in events:
        if day<'2025':
            continue
        hit='cut' in d
        if arm=='counter' and not hit:
            continue
        w=min(cap,weight(prior))
        left=0.
        if arm=='reverse' and hit:
            left,r=combine(d['cut'],d['counter'])
            if ref:
                check=ref(d['cut'],d['counter'])
                if max(abs(left-check[0]),abs(r-check[1]))>1e-10:
                    raise ValueError('budget mismatch')
        else:
            tag='counter' if arm=='counter' else ('cut' if hit and arm=='exit' else 'hold')
            r=mean(d[tag])
        if day.startswith('2026'):
            margin=w*nav
            fixed*=1+cap*r
            nav+=margin*r
            high=max(high,fixed)
            peak=max(peak,nav)
            fdd=max(fdd,1-fixed/high)
            dd=max(dd,1-nav/peak)
            rows.append(dict(arm=arm,lev=lev,bp=bp,date=day,inside=int(hit),prior=len(prior),
                             weight=w,margin=margin,second_fraction=left,ret=r,fixed=fixed,kelly=nav))
        prior.append(r)
    returns=sorted(r['ret'] for r in rows)
    return dict(arm=arm,lev=lev,bp=bp,n=len(rows),used=sum(r['weight']>0 for r in rows),
                fixed=fixed,kelly=nav,fixed_dd=100*fdd,kelly_dd=100*dd,
                no_best=1000*prod(1+cap*r for r in returns[:-1])),rows


def run(ref=None):
    a=pd.read_csv(ROOT/'btc121-130/baskets.csv')
    if set(zip(a.lev,a.bp))!={(l,b) for l in (3,5,10) for b in (11,22)}:
        raise ValueError('scenarios')
    totals,tape=[],[]
    for (lev,bp),z in a.groupby(['lev','bp']):
        events=list(grid(z))
        if len(events)!=121:
            raise ValueError('calendar')
        for arm in ('hold','exit','counter','reverse'):
            t,rows=account(events,arm,lev,bp,ref)
            totals.append(t)
            tape.extend(rows)
    if not ref:
        for name,obj in [('accounts',totals),('ledger',tape)]:
            pd.DataFrame(obj).to_csv(name+'.csv',index=False,float_format='%.12g')

if __name__=='__main__':
    run()
