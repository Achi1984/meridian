from collections import Counter
import pandas as pd

def concentration(dates):
    n=len(dates)
    if not n:
        return 0,0.,0.
    c=Counter(dates)
    return len(c),max(c.values())/n,n*n/sum(i*i for i in c.values())

def run(ref=None):
    a=pd.read_csv('../btc301-310/trend.csv',parse_dates=['start'])
    b=pd.read_csv('../btc291-300/phase.csv',parse_dates=['start'])
    d=a.merge(b[['symbol','start','breakout']],on=['symbol','start'],validate='one_to_one')
    if len(d)!=126 or d.breakout.isna().any():
        raise ValueError('calendar')
    d['focus']=d.accelerating==(d.symbol=='ALGO')
    out=[]
    for (symbol,focus),x in d.groupby(['symbol','focus']):
        for year in ['history',2022,2023,2024,2025,2026]:
            g=x[x.start.dt.year<2026] if year=='history' else x[x.start.dt.year==year]
            dates=g.breakout.tolist()
            v=concentration(dates)
            if ref and any(abs(p-q)>1e-10 for p,q in zip(v,ref(dates),strict=True)):
                raise ValueError('reference')
            out.append(dict(symbol=symbol,focus=focus,year=year,n=len(g),dates=v[0],largest=v[1],effective=v[2]))
    d.to_csv('groups.csv',index=False,float_format='%.15g')
    pd.DataFrame(out).to_csv('concentration.csv',index=False,float_format='%.12g')

if __name__=='__main__':
    run()
