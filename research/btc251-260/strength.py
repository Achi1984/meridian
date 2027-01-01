"""BTC190 residual, through the signal close. Times UTC."""
from pathlib import Path
import pandas as pd
import numpy as np
import sys,hashlib,zipfile
sys.path.insert(0,str(Path('../btc231-240').resolve()))
from shock import load,fetch

def minute(folder,name):
    digest,key=next(x.split() for x in Path('../'+folder+'/pins.txt').read_text().splitlines() if x.endswith('/'+name+'.zip'))
    p=Path('../'+folder+'/cache')/(name+'.zip')
    if not p.exists():
        p,_=fetch(key)
    if hashlib.sha256(p.read_bytes()).hexdigest()!=digest:
        raise ValueError(name)
    with zipfile.ZipFile(p) as z:
        with z.open(z.namelist()[0]) as f:
            header=None if f.read(1).isdigit() else 0
    a=pd.read_csv(p,header=header,usecols=[0,4,5,9])
    a.columns=['ms','close','volume','buy']
    a.index=pd.to_datetime(a.ms,unit='ms')
    m=pd.Timestamp(name[-7:]+'-01')
    if not a.index.equals(pd.date_range(m,m+pd.offsets.MonthBegin(),freq='min',inclusive='left')):
        raise ValueError('calendar')
    if name=='DOTUSDT-1m-2023-11':
        key='daily/aggTrades/DOTUSDT/DOTUSDT-aggTrades-2023-11-30.zip'
        q=Path('../qt541-560/cache')/Path(key).name
        if not q.exists():
            q,_=fetch(key)
        if hashlib.sha256(q.read_bytes()).hexdigest()!='51944e9f1a886418b2a5ac8076a6cec07236d75789ece494abbc9f2bea9f7e28':
            raise ValueError('trade digest')
        tape=pd.read_csv(q)
        ms=1701347700000
        z=tape[tape.transact_time.between(ms,ms+59999)]
        if z.agg_trade_id.duplicated().any() or abs(z.quantity.sum()-28034.2)>1e-6 or abs(z[~z.is_buyer_maker].quantity.sum()-12524.4)>1e-6:
            raise ValueError('tape')
        a.loc[a.ms==ms,'volume']=z.quantity.sum()
    if not a.buy.between(0,a.volume).all() or not (a.close>0).all():
        raise ValueError('bars')
    return a.resample('15min',label='right').agg(dict(close='last',volume='sum',buy='sum'))

def features(alt,btc):
    a,b=np.asarray(alt,float),np.asarray(btc,float)
    if a.shape!=(101,) or b.shape!=(101,) or not np.isfinite([a,b]).all() or min(a.min(),b.min())<=0:
        raise ValueError('prices')
    x,y=[z[1:97]/z[:96]-1 for z in (a,b)]
    if not np.var(y)>0:
        raise ValueError('beta')
    beta=np.mean((x-x.mean())*(y-y.mean()))/np.var(y)
    u,v=[z[-1]/z[-5]-1 for z in (a,b)]
    return dict(beta=beta,coin=u,btc=v,residual=u-beta*v)

def run(ref=None):
    a=pd.read_csv('../btc241-250/events.csv',parse_dates=['start']).query('warm')
    out=[]
    for (s,y),g in a.groupby(['symbol',a.start.dt.year]):
        src={'XRP':'btc191-200','ADA':'btc181-190','XLM':'btc181-190','DOT':'btc211-220'}.get(s,'btc201-210' if y<2024 else 'btc171-180')
        ms=[f'{y-1}-12']+[f'{y}-{m:02}' for m in range(1,12)]
        btc=pd.concat(load('btc211-220','BTCUSDT-15m-'+m).close for m in ms)
        btc.index+=pd.Timedelta('15min')
        p=pd.concat(minute(src,s+'USDT-1m-'+m) for m in ms)
        for r in g.itertuples():
            t=r.start-pd.Timedelta('1min')
            ix=pd.date_range(end=t,periods=101,freq='15min')
            v=p.loc[ix]
            if v.close.iloc[-1]!=r.close or v.volume.iloc[-1]<=0:
                raise ValueError('signal')
            xs,ys=v.close.tolist(),btc.loc[ix].tolist()
            f=features(xs,ys)
            if ref and abs(ref(xs,ys)-f['residual'])>1e-10:
                raise ValueError('reference')
            out.append(dict(symbol=s,start=r.start,failed=r.failed,**f,
                vol=v.volume.iloc[-1]/v.volume.iloc[-97:-1].median(),buy=v.buy.iloc[-1]/v.volume.iloc[-1]))
    d=pd.DataFrame(out)
    if len(d)!=581 or d.duplicated(['symbol','start']).any():
        raise ValueError('coverage')
    shared=d[d.symbol.isin(['ALGO','DOT'])].groupby('start').size()
    d['joint']=d.symbol.isin(['ALGO','DOT'])&d.start.isin(shared[shared==2].index)
    d['strong']=d.residual>0
    if not ref:
        d.to_csv('strength.csv',index=False,float_format='%.14g')
        d.groupby(['symbol',d.start.dt.year.rename('year')]).agg(n=('start','size'),
            strong=('strong','sum'),joint=('joint','sum'),failed=('failed','sum')).to_csv('coverage.csv')
    return len(d)

if __name__=='__main__':
    print(run())
