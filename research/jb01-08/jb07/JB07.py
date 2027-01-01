"""JB07. Place original BTCUSDT-5m-data.csv, ETHUSDT-5m-data.csv next to this file.
Alternative: headerless first six columns of source rows 281000 to 328999 in BTC.csv, ETH.csv.
"""
import pandas as pd, numpy as np
from pathlib import Path
rows=[]
def read(sym):
    path=Path(sym+'USDT-5m-data.csv')
    args=dict(header=None,names=['timestamp','open','high','low','close','volume'],index_col=0,parse_dates=[0],usecols=range(6))
    df=(pd.read_csv(path,skiprows=280999,nrows=48000,**args) if path.exists() else pd.read_csv(sym+'.csv',**args))
    assert df.index.is_unique and df.index.is_monotonic_increasing and df.index.max().year<2027 and not df.isna().any().any()
    assert (df.low<=df[['open','close']].min(axis=1)).all() and (df.high>=df[['open','close']].max(axis=1)).all() and (df.low>0).all()
    return df.loc['2020-05-01':'2020-09-30',['open','high','low','close']]
def test(sym,bars):
    bars=bars.copy()
    bars['trend']=np.sign(bars.close.ewm(span=8,adjust=False).mean()-bars.close.ewm(span=21,adjust=False).mean())
    history=[]
    minute=bars[['open','high','low','close']].to_numpy().reshape(-1,1,4)
    offset=0
    for date,g in bars.groupby(bars.index.date):
        m=minute[offset:offset+len(g)]
        offset+=len(g)
        levels=sorted(set(v for pair in history[-5:] for v in pair))
        history.append((g.high.max(),g.low.min()))
        if len(history)<=5:continue
        pending={}
        a=g.to_numpy()
        busy=-1
        for i,(o,h,l,c,s) in enumerate(a[:-1]):
            if i<=busy or not s:
                pending.clear()
                continue
            prev=a[i-1,3] if i else o
            signals=[]
            for x,b in list(pending.items()):
                if s!=b[0] or i-b[1]>6 or (c-x)*s<=0:
                    del pending[x]
                elif l<=x<=h:
                    del pending[x]
                    if (c-o)*s>0:signals.append((x,b[1]))
            for x in levels:
                if (prev-x)*s<=0<(c-x)*s:
                    pending[x]=(s,i)
            if not signals:continue
            x,bi=min(signals,key=lambda z:abs(c-z[0]))
            targets=[v for v in levels if (v-c)*s>0]
            if not targets:continue
            target=min(targets,key=lambda v:abs(c-v))
            stop=l-.01 if s>0 else h+.01
            entry=a[i+1,0]
            if (entry-stop)*s<=0 or (entry-x)*s<=0 or (target-entry)*s<=0:continue
            qty=min(1000/entry,5/abs(entry-stop))
            pending.clear()
            for k,(op,hi,lo,cl) in enumerate(m[i+1:].reshape(-1,4)):
                price,why=cl,'Ende'
                if (op-stop)*s<=0:price,why=op,'Stopp';break
                if (op-target)*s>=0:price,why=target,'Ziel';break
                if (lo<=stop if s>0 else hi>=stop):price,why=stop,'Stopp';break
                if (hi>=target if s>0 else lo<=target):price,why=target,'Ziel';break
            busy=i+1+k
            gross=(price-entry)*s*qty
            cost=(entry+price)*qty*.0006
            rows.append(dict(symbol=sym,mode='retest',side='Long' if s>0 else 'Short',breakout=g.index[bi],level=x,entrytime=g.index[i+1],entry=entry,qty=qty,stop=stop,target=target,exitbar=g.index[busy],exit=price,reason=why,gross=gross,cost=cost,net=gross-cost,double=gross-2*cost))
frames={s:read(s) for s in ('BTC','ETH')}
idx=pd.date_range('2020-05-01',min(f.index.max().normalize() for f in frames.values()),freq='5min',inclusive='left')
ok=np.array([idx.isin(f.index) for f in frames.values()]).all(axis=0).reshape(-1,288).all(axis=1)
dates=idx[::288]
print('Excluded UTC days:',dates[~ok].tolist())
for group in np.split(dates[ok],np.flatnonzero(np.diff(dates[ok])>pd.Timedelta(days=1))+1):
    if len(group)<=5:continue
    print('Eligible',group[5],group[-1],len(group)-5)
    for symbol,f in frames.items():test(symbol,f.loc[group[0]:group[-1]+pd.Timedelta(minutes=1435)])
d=pd.DataFrame(rows)
assert (d.breakout<d.entrytime).all() and (d.entrytime<=d.exitbar).all()
for sym,g in d.groupby('symbol'):
    assert (g.entrytime.iloc[1:].values>g.exitbar.iloc[:-1].values).all()
d.to_csv('JB07_trades.csv',index=False,float_format='%.8f')
def stats(g):
    n=g.net
    eq=np.r_[1000,1000+n.cumsum()]
    return pd.Series(dict(trades=len(g),win=100*(n>0).mean(),gross=g.gross.sum(),net=n.sum(),double=g.double.sum(),dd=100*(eq/np.maximum.accumulate(eq)-1).min(),ex5=n.sum()-n.nlargest(5).sum()))
for by in ['symbol',['symbol','side']]:print(d.groupby(by)[['net','gross','double']].apply(stats).round(4).to_string())
