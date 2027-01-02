import pandas as pd

def run():
    x=pd.read_csv('../btc311-320/groups.csv',parse_dates=['start'])
    a=pd.read_csv('../qt721-740/audit.csv',parse_dates=['start'])
    d=a.merge(x[['start','symbol','focus','breakout']],on=['start','symbol'],validate='one_to_one')
    if len(d)!=126:
        raise ValueError('calendar')
    rows=[]
    for (s,f),z in d.groupby(['symbol','focus']):
        for label in ('history','discovery',2022,2023,2024,2025,'drop2022','drop2023','drop2024','drop2025'):
            y=z.start.dt.year
            if label=='discovery':
                g=z[y==2026]
            elif label=='history':
                g=z[y<2026]
            elif isinstance(label,int):
                g=z[y==label]
            else:
                g=z[(y<2026)&(y!=int(label[4:]))]
            h=g[g.entry>0]
            dates=h.groupby(h.start.dt.date).stress.sum()
            clusters=h.groupby('breakout').stress.sum()
            rows.append(dict(symbol=s,focus=f,period=label,n=len(g),fills=len(h),net=h.net.sum(),
                  stress=h.stress.sum(),ex3=h.stress.sum()-dates.clip(lower=0).nlargest(3).sum(),
                  ex_cluster=h.stress.sum()-clusters.clip(lower=0).nlargest(1).sum()))
    pd.DataFrame(rows).to_csv('stability.csv',index=False,float_format='%.10g')

if __name__=='__main__':
    run()
