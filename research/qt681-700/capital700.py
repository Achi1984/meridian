"""Half the budget per symbol, strictly completed history only."""
from pathlib import Path
import sys
import pandas as pd
sys.path.insert(0,str(Path('../qt441-460').resolve()))
from capital import weight

def cluster(a,col):
    groups=[]
    for r in a.sort_values('start').itertuples():
        t=r.start
        end=t+pd.Timedelta(minutes=120 if r.entry else 1)
        if not groups or t>=groups[-1][1]:
            groups.append([t,end,0.,0])
        g=groups[-1]
        g[1]=max(g[1],end)
        g[2]+=getattr(r,col)/2000
        g[3]+=int(r.entry>0)
    return [g for g in groups if g[3]]

def simulate(a,col,ref=None):
    if a[col].isna().any():
        return dict(status='incomplete'),[]
    if (a.sort_values('start').groupby('symbol').start.diff()<pd.Timedelta('120min')).any():
        raise ValueError('overlap')
    nav=dict.fromkeys(('kelly','fixed','matched'),1000.)
    peak=nav.copy()
    dd=dict.fromkeys(nav,0.)
    history=[]
    records=[]
    for start,end,pnl,fills in cluster(a,col):
        prev=[x for t,x in history if t<start]
        w=weight(prev)
        if ref and abs(w-ref(prev))>1e-10:
            raise ValueError('reference')
        if not 0<=w<=.25:
            raise ValueError('cap')
        history.append((end,pnl))
        for k,size in zip(nav,[w,.25,.25 if len(prev)>=30 else 0.]):
            nav[k]+=min(1000.,nav[k])*size*pnl
            peak[k]=max(peak[k],nav[k])
            dd[k]=max(dd[k],100*(1-nav[k]/peak[k]))
        records.append(dict(start=start,end=end,history=len(prev),weight=w,pnl=pnl,fills=fills,**nav))
    return dict(status='ok',groups=len(records),active=sum(r['weight']>0 for r in records),
                **{k:v-1000 for k,v in nav.items()},**{k+'_dd':v for k,v in dd.items()}),records

def summarize(a):
    filled=a[a.entry>0]
    missing=filled.net.isna()
    row=dict(signals=len(a),entries=len(filled),incomplete=missing.sum(),
             partial=sum(filled.entry<999.99999),under2x=sum(filled.capacity<2),
             covered=filled.net.sum(),diagnostic=filled.net.fillna(filled.late).sum(min_count=len(filled)))
    if not missing.any():
        days=filled.groupby(filled.start.dt.date).stress.sum()
        row.update(wins=sum(filled.net>0),net=filled.net.sum(),stress=days.sum(),
                   ex3=days.sum()-days.clip(lower=0).nlargest(3).sum())
    return row

def run(ref=None):
    new=pd.read_csv('ledger.csv',parse_dates=['start'])
    old=pd.read_csv('../qt661-680/ledger.csv',parse_dates=['start'])
    d=new[new.start.dt.year<2026]
    summaries=[]
    for s,g in d.groupby('symbol'):
        for year in [2022,2023,2024,2025,'all','ex2022','ex2025']:
            z=g if year=='all' else g[g.start.dt.year>2022] if year=='ex2022' else g[g.start.dt.year<2025] if year=='ex2025' else g[g.start.dt.year==year]
            summaries.append(dict(symbol=s,year=year,**summarize(z)))
    pd.DataFrame(summaries).to_csv('years.csv',index=False,float_format='%.12g')
    legs=pd.concat([d[d.symbol=='XRP'],old[((old.symbol=='ALGO')&(old.side==1))|
                    ((old.symbol=='XRP')&(old.side==-1))]])
    legs=legs[legs.start.dt.month<=11]
    results=[]
    path=[]
    for label,z in [('history',legs[legs.start.dt.year<2026]),('discovery',legs[legs.start.dt.year==2026]),('combined',legs)]:
        for col in ['net','stress']:
            result,records=simulate(z,col,ref)
            results.append(dict(period=label,cost=col,**result))
            if label=='combined':
                path.extend(dict(cost=col,**r) for r in records)
    pd.DataFrame(results).to_csv('portfolio.csv',index=False,float_format='%.12g')
    pd.DataFrame(path).to_csv('curve.csv',index=False,float_format='%.12g')
    print(pd.DataFrame(results).to_string(index=False))
if __name__=='__main__':
    run()
