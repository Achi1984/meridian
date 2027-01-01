"""BTC181-190. Frozen BTC180 signal schedule, no search."""
import pandas as pd
import numpy as np
from inputs190 import get
from periods import candles,net,passive

TICK={'ALGO':.00001,'XLM':.00001,'ADA':.0001}

def measure(bars,market,i,ref=None):
    if i<101:
        raise ValueError('history')
    alt=bars.close.iloc[i-101:i].to_numpy()
    btc=market.iloc[i-101:i].to_numpy()
    x=alt[1:-4]/alt[:-5]-1
    y=btc[1:-4]/btc[:-5]-1
    if len(x)!=96 or np.var(y)<=0:
        raise ValueError('beta')
    beta=np.mean((x-x.mean())*(y-y.mean()))/np.var(y)
    u=alt[-1]/alt[-5]-1
    v=btc[-1]/btc[-5]-1
    residual=u-beta*v
    if ref and abs(ref(x.tolist(),y.tolist(),float(u),float(v))-residual)>1e-10:
        raise ValueError('reference')
    row=bars.iloc[i-1]
    return dict(residual=residual,vol_ratio=row.volume/bars.volume.iloc[i-97:i-1].median(),
                pullback=1-row.close/row.high,beta=beta)

def year(files,y,sym,ref=None):
    ms=[f'{y}-{m:02}' for m in range(1,12)]
    months=[f'{y-1}-12']+ms
    btc=candles(files,[f'{y-1}-11']+months,'BTCUSDT','1d','1D').open
    prev=btc.shift().rolling(20)
    state=(btc>prev.max()).astype(int)-(btc<prev.min()).astype(int)
    state=state.loc[months[0]:].replace(0,np.nan).ffill().fillna(0)
    a=candles(files,months,sym+'USDT','1m','1min')
    rate=pd.concat(pd.read_csv(files[f'{sym}USDT-fundingRate-{m}.zip']) for m in ms)
    raw=pd.to_datetime(rate.calc_time,unit='ms')
    rate.index=raw.dt.round('h')
    if ((raw-rate.index).abs().max()>pd.Timedelta('1min') or rate.index[0]!=pd.Timestamp(ms[0]+'-01')
        or not (rate.index.to_series().diff().iloc[1:]==pd.to_timedelta(rate.funding_interval_hours.iloc[1:],unit='h')).all()
        or rate.index[-1]+pd.Timedelta(hours=int(rate.funding_interval_hours.iloc[-1]))<pd.Timestamp(f'{y}-12-01')
        or not np.isfinite(rate.last_funding_rate).all()):
        raise ValueError('funding')
    fund=(rate.last_funding_rate*a.open.loc[rate.index]).reindex(a.index,fill_value=0).cumsum()
    bars=a.resample('15min').agg(dict(open='first',high='max',close='last',volume='sum'))
    market=candles(files,months,'BTCUSDT','15m','15min').close
    b=bars.shift()
    ok=((b.high>=1.02*bars.open.shift(4)) & (b.close<b.open) & (b.close<=.995*b.high)
        & (b.volume>=1.5*b.volume.shift().rolling(96).median()))
    free=pd.Timestamp(f'{y}-01-01')
    for s in bars.index[ok]:
        if s<free or s>bars.index[-11]:
            continue
        free=s+pd.Timedelta('120min')
        t=s+pd.Timedelta('1min')
        e=t+pd.Timedelta('120min')
        trend=int(state.asof(s-pd.Timedelta('1ns')))
        row=a.loc[t]
        if min(row.volume,a.volume.at[e])<=0:
            print('Excluded zero volume',t,row.volume,a.volume.at[e])
            continue
        lim=passive(1,row.open,row.low,row.high,TICK[sym])
        features=measure(bars,market,bars.index.get_loc(s),ref)
        for k in (1,2):
            def value(price,fee):
                return net(1,price,a.open.at[e],1000,1000*(fund.at[e]-fund.at[t])/price,fee*k,7*k)
            yield dict(symbol=sym,**features,start=t,state=trend,cost=k,opening=row.open,limit=lim,taker=value(row.open,7),maker=value(lim,2) if lim else 0)

def run(ref=None):
    files=get()
    rows=[]
    for y in (2024,2025,2026):
        for sym in (TICK if y==2026 else ['ALGO']):
            rows.extend(year(files,y,sym,ref))
    a=pd.DataFrame(rows)
    totals=[]
    for (sym,y,k),g in a.groupby(['symbol',a.start.dt.year,'cost']):
        up=g.state==1
        strong=g.residual>0
        for label,z in [('all',g),('up',g[up]),('strong',g[strong]),('both',g[up&strong]),('up_other',g[up&~strong])]:
            totals.append(dict(symbol=sym,year=y,cost=k,filter=label,n=len(z),fills=z.limit.count(),
                net=z.maker.sum(),direct=z.taker.sum(),ex3=z.maker.sum()-z.maker.nlargest(3).sum()))
    z=a[(a.symbol=='ALGO')&(a.start.dt.year==2026)&(a.cost==1)&(a.state==1)].copy()
    z['date']=z.start.dt.strftime('%Y-%m-%d')
    z.loc[~z.date.isin(['2026-09-28','2026-10-08']),'date']='other'
    if not ref:
        a[(a.start.dt.year==2026)&(a.state==1)][['symbol','start','state','cost','limit','maker']].to_csv('up26.csv',index=False,float_format='%.12g')
        a.to_csv('transfer.csv',index=False,float_format='%.12g')
        pd.DataFrame(totals).to_csv('summary.csv',index=False,float_format='%.10g')
        z.groupby('date').agg(n=('maker','size'),vol_ratio=('vol_ratio','median'),
          residual=('residual','median'),pullback=('pullback','median'),net=('maker','sum')).to_csv('features.csv')

if __name__=='__main__':
    run()
