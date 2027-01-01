"""One fixed budget per connected group of overlapping reservations."""
import sys
import pandas as pd
from pathlib import Path
sys.path.insert(0,str(Path('../qt441-460').resolve()))
from capital import weight

def cluster(frame):
    group=0
    free={}
    stop=pd.Timestamp.min
    for r in frame.sort_values(['start','symbol']).itertuples():
        t=r.start
        if t>=stop:
            group+=1
        if free.get(r.symbol,pd.Timestamp.min)>t:
            raise ValueError('duplicate reservation')
        end=t+pd.Timedelta(minutes=1 if pd.isna(r.limit) else 120)
        free[r.symbol]=end
        stop=max(stop,end)
        count=sum(x>t for x in free.values())
        if count>3:
            raise ValueError('budget')
        yield dict(start=t,end=end,symbol=r.symbol,group=group,reserved=count,
                   filled=int(pd.notna(r.limit)),pnl=r.maker)

def simulate(frame):
    events=pd.DataFrame(cluster(frame))
    results=[]
    hist=[]
    nav=fixed=peak=1000.
    dd=0.
    for num,g in events.groupby('group'):
        t=g.start.min()
        prev=[r for end,r in hist if end<t]
        w=weight(prev)
        rate=g.pnl.sum()/3000
        if g.filled.sum():
            hist.append((g.end.max(),rate))
        size=w*min(1000,nav)
        nav+=size*rate
        fixed+=.25*min(1000,fixed)*rate
        peak=max(peak,nav)
        dd=max(dd,1-nav/peak)
        results.append(dict(group=num,start=t,end=g.end.max(),n=len(g),fills=g.filled.sum(),
            peak_reserved=g.reserved.max(),prior=len(prev),weight=w,per_market=size/3,
            ret=rate,kelly=nav,fixed=fixed,dd_pct=100*dd))
    return events,pd.DataFrame(results)

def run():
    data=pd.read_csv('../btc181-190/up26.csv',parse_dates=['start'])
    out=[]
    detail=[]
    for cost,g in data.groupby('cost'):
        if set(g.symbol)!={'ALGO','ADA','XLM'} or not g.state.eq(1).all():
            raise ValueError('universe')
        x,d=simulate(g)
        d['cost']=cost
        detail.append(d)
        last=d.iloc[-1]
        out.append(dict(cost=cost,signals=len(x),fills=x.filled.sum(),groups=len(d),
           concurrent=(d.peak_reserved>1).sum(),max_reserved=x.reserved.max(),
           weighted=((d.weight>0)&(d.fills>0)).sum(),kelly=last.kelly,
           fixed=last.fixed,dd_pct=last.dd_pct))
    pd.concat(detail).to_csv('groups.csv',index=False,float_format='%.10g')
    pd.DataFrame(out).to_csv('accounts.csv',index=False,float_format='%.10g')

if __name__=='__main__':
    run()
