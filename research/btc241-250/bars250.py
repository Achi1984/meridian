"""Signal clock in UTC. All windows fixed before the comparison."""
from pathlib import Path
import sys
import pandas as pd
import numpy as np
sys.path[:0]=[str(Path('../'+d).resolve()) for d in ('btc231-240','btc221-230')]
from shock import load
from check230 import archive,flags

def signal(h,l,c):
    if len(h)!=21 or not (len(l)==len(c)==21) or not np.isfinite([h,l,c]).all():
        raise ValueError('history')
    if any(not 0<x<=y<=z for x,y,z in zip(l,c,h)):
        raise ValueError('bar')
    rows=list(zip(h[-15:-1],l[-15:-1],c[-16:-2]))
    atr=sum(max(hi,prev)-min(lo,prev) for hi,lo,prev in rows)/14
    level=max(h[:-1])
    return bool(h[-1]>level>=c[-1]),atr,level,rows

def exit_minutes(close,atr,next_closes):
    if len(next_closes)!=7 or not np.isfinite([close,atr,*next_closes]).all() or min(close,atr,*next_closes)<=0:
        raise ValueError('price')
    return next((i*15 for i,x in enumerate(next_closes,1) if x<=close-2*atr),120)

def run(atr_ref=None,failed_ref=None):
    a=pd.read_csv('../btc221-230/calendar.csv',parse_dates=['start'])
    b=pd.read_csv('../btc191-200/panel.csv',parse_dates=['start'])
    b=b[b.symbol.isin(['ADA','XLM','XRP'])&(b.cost==1)]
    d=pd.concat([a,b[['symbol','start']]],ignore_index=True)
    if len(d)!=898 or d.duplicated(['symbol','start']).any():
        raise ValueError('schedule')
    btc=pd.concat(archive('btc211-220','BTCUSDT-1d-'))
    out=[]
    for (s,y),g in d.groupby(['symbol',d.start.dt.year]):
        src={'XRP':'btc191-200','ADA':'btc181-190','XLM':'btc181-190','DOT':'btc211-220'}.get(s,'btc201-210' if y<2024 else 'btc171-180')
        ms=[f'{y}-{m:02}' for m in range(1,12)]
        p=pd.concat(load(src,s+'USDT-1m-'+m) for m in [f'{y-1}-12']+ms)
        f=pd.concat(load(src,s+'USDT-fundingRate-'+m) for m in ms)
        f.index=pd.to_datetime(f.calc_time,unit='ms').dt.round('h')
        if f.index.has_duplicates or not np.isfinite(f.last_funding_rate).all():
            raise ValueError('rates')
        paid=(f.last_funding_rate*p.open.loc[f.index]).reindex(p.index,fill_value=0).cumsum()
        z=p.resample('15min',label='right').agg(dict(high='max',low='min',close='last'))
        for r in g.itertuples():
            t=r.start
            warm=flags(btc,t)[0]
            if pd.notna(r.warm) and warm!=r.warm:
                raise ValueError('phase')
            i=z.index.get_loc(t-pd.Timedelta('1min'))
            hist=z.iloc[i-20:i+1]
            h,l,c=[hist[col].tolist() for col in ('high','low','close')]
            failed,atr,level,rows=signal(h,l,c)
            if atr_ref and abs(atr_ref(rows)-atr)>1e-10:
                raise ValueError('atr')
            if failed_ref and failed_ref(h[:-1],h[-1],c[-1])!=failed:
                raise ValueError('level')
            m=exit_minutes(c[-1],atr,z.close.iloc[i+1:i+8].tolist())
            v=t+pd.Timedelta(minutes=m)
            e=t+pd.Timedelta('120min')
            if min(p.volume.loc[[v,t,e]])<=0:
                raise ValueError('volume')
            out.append(dict(symbol=s,start=t,warm=warm,failed=failed,level=level,high=h[-1],
                close=c[-1],atr=atr,minutes=m,opening=p.open.at[t],early=p.open.at[v],
                end=p.open.at[e],paid=paid.at[v]-paid.at[t],full_paid=paid.at[e]-paid.at[t]))
    x=pd.DataFrame(out)
    if not (atr_ref or failed_ref):
        x.to_csv('events.csv',index=False,float_format='%.12g')
        x.groupby(['symbol','warm']).agg(n=('start','size'),failed=('failed','sum'),
            early=('minutes',lambda z:(z<120).sum())).to_csv('coverage.csv')
    return len(x)

if __name__=='__main__':
    print(run())
