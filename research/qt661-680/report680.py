from pathlib import Path
import pandas as pd
import sys
sys.path.insert(0,str(Path('../qt441-460').resolve()))
from capital import weight

def totals(d):
    if d.net.isna().any():
        return dict(n=len(d),fills=sum(d.entry>0),incomplete=d.net.isna().sum(),
                    covered_net=d.net.sum(),late_total=d.net.fillna(d.late).sum(min_count=len(d)))
    days=d.groupby(d.start.dt.date).stress.sum()
    return dict(incomplete=0,n=len(d),fills=sum(d.entry>0),wins=sum(d.net>0),net=d.net.sum(),
                stress=d.stress.sum(),ex3=days.sum()-days.clip(lower=0).nlargest(3).sum(),
                entry=d.entry.sum(),worst=d.required.max())

def portfolio(d,col,n):
    if d[col].isna().any():
        return dict(status='incomplete')
    groups=[]
    for r in d.sort_values('start').itertuples():
        t=r.start
        end=t+pd.Timedelta(minutes=120 if r.entry else 1)
        if not groups or groups[-1][1]<=t:
            groups.append([t,end,0.,0])
        g=groups[-1]
        g[1]=max(g[1],end)
        g[2]+=getattr(r,col)/(1000*n)
        g[3]+=int(r.entry>0)
    hist=[]
    nav=peak=fixed=1000.
    active=dd=0
    for start,end,pnl,fills in groups:
        if not fills:
            continue
        w=weight([x for t,x in hist if t<start])
        hist.append((end,pnl))
        active+=int(w>0)
        nav+=min(nav,1000)*w*pnl
        fixed+=min(fixed,1000)*.25*pnl
        peak=max(peak,nav)
        dd=max(dd,1-nav/peak)
    return dict(status='complete',groups=len(hist),active=active,kelly=nav-1000,dd_pct=dd*100,fixed=fixed-1000)

def run():
    a=pd.read_csv('ledger.csv',parse_dates=['start'])
    al=a[a.symbol=='ALGO']
    others=a[a.symbol!='ALGO']
    sections=dict(list(a.groupby('symbol')))
    sections.update(old=al[al.start.dt.month!=12],dec=al[al.start.dt.month==12],transfer=others)
    for year,b in al.groupby(al.start.dt.year):
        sections[str(year)]=b
    stats=[dict(scope=s,side=side,**totals(z)) for s,b in sections.items() for side,z in b.groupby('side')]
    pd.DataFrame(stats).to_csv('stats.csv',index=False,float_format='%.10g')
    budget=[]
    for s,b,n in [('ALGO',al,1),('transfer',others,8),('common',a[(a.start.dt.year==2026)&(a.start.dt.month!=12)],9)]:
        for side,z in b.groupby('side'):
            if (z.sort_values('start').groupby('symbol').start.diff()<pd.Timedelta('120min')).any():
                raise ValueError('overlap')
            for col in ['net','stress']:
                budget.append(dict(scope=s,side=side,cost=col,**portfolio(z,col,n)))
    pd.DataFrame(budget).to_csv('capital.csv',index=False,float_format='%.10g')
    risk=[]
    for (s,side),z in a[a.entry>0].groupby(['symbol','side']):
        for lev in (3,5,10):
            risk.append(dict(symbol=s,side=side,leverage=lev,n=len(z),breaches=sum(z.required>=1/lev),
                margin_per_1000=1000/lev,worst_buffer_pct=100*(1/lev-z.required.max()),
                pooled_roi_pct=100*lev*z.net.sum()/z.entry.sum() if z.net.notna().all() and (z.required<1/lev).all() else None))
    pd.DataFrame(risk).to_csv('margin.csv',index=False,float_format='%.10g')
if __name__=='__main__':
    run()
