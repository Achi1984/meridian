from expand import tr,Path,pd
import numpy as np
from hashlib import sha256

def prior(f,t):
    z=f[f.index<t].tail(2)
    if len(z)!=2:
        return np.nan,np.nan
    return z.iloc[-1],z.iloc[-1]-z.iloc[0]

def run():
    a=pd.read_csv('events.csv',parse_dates=['start'])
    out=[]
    pins={}
    for folder in ('../btc171-180','../btc181-190','.'):
        for line in (Path(folder)/'pins.txt').read_text().splitlines():
            h,k=line.split()
            pins[k.split('/')[-1]]=h
    def read(name):
        for folder in ('cache','../btc181-190/cache','../btc171-180/cache','../qt161-180/minutes','../btc02-10/data','../btc11-20/data'):
            p=Path(folder)/name
            if p.exists() and sha256(p.read_bytes()).hexdigest()==pins[name]:
                return pd.read_csv(p)
        raise ValueError(name)
    for (s,y),g in a.groupby(['symbol',a.start.dt.year]):
        ms=[f'{y}-{m:02}' for m in range(1,12)]
        raw=pd.concat(read(s+'USDT-fundingRate-'+m+'.zip') for m in ms)
        raw.index=pd.to_datetime(raw.calc_time,unit='ms')
        rates=raw.last_funding_rate.sort_index()
        p=pd.concat(read(s+'USDT-1m-'+m+'.zip')[['open_time','close']] for m in [f'{y-1}-12']+ms)
        p.index=pd.to_datetime(p.open_time,unit='ms')
        for r in g.itertuples():
            t=r.start-pd.Timedelta('1min')
            ret=p.close.at[t-pd.Timedelta('1min')]/p.close.at[t-pd.Timedelta('61min')]-1
            last,diff=prior(rates,t)
            out.append(dict(symbol=s,start=r.start,cost=r.cost,vol=r.vol_ratio,pullback=r.pullback,
                 hour=ret,funding=last,change=diff,maker=r.maker))
    pd.DataFrame(out).to_csv('panel.csv',index=False,float_format='%.12g')

if __name__=='__main__':
    run()
