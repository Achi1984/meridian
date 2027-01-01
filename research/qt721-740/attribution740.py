import pandas as pd

def describe(g):
    h=g[g.entry>0]
    day=h.groupby(h.start.dt.date).stress.sum()
    return dict(signals=len(g),fills=len(h),losses=sum(h.net<0),net=h.net.sum(),
                stress=day.sum(),ex3=day.sum()-day.clip(lower=0).nlargest(3).sum())

def shared(g,freq):
    h=g[g.entry>0]
    totals=h.groupby([h.start.dt.to_period(freq),'symbol']).net.sum().unstack().reindex(columns=['ALGO','XRP'])
    joint=totals.dropna()
    return dict(freq=freq,active=len(totals),both=len(joint),both_negative=sum((joint<0).all(axis=1)),
        loss_periods=sum(totals.sum(axis=1)<0),worst=totals.sum(axis=1).min())

def run():
    a=pd.read_csv('audit.csv',parse_dates=['start'])
    rows=[]
    common=[]
    for label,g in [('history',a[a.start.dt.year<2026]),('discovery',a[a.start.dt.year==2026])]:
        for freq in ['D','W-SUN','M']:
            common.append(dict(period=label,**shared(g,freq)))
        for s,b in g.groupby('symbol'):
            for feature in ['phase','accelerating']:
                for value,z in b.groupby(feature):
                    rows.append(dict(period=label,symbol=s,feature=feature,value=value,**describe(z)))
    pd.DataFrame(common).to_csv('shared.csv',index=False,float_format='%.12g')
    pd.DataFrame(rows).to_csv('diagnostics.csv',index=False,float_format='%.12g')
if __name__=='__main__':
    run()
