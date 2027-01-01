from inputs280 import keys,collect,coins,Path,sys
import numpy as np
import pandas as pd
import zipfile

def read(f):
    with zipfile.ZipFile(f) as z, z.open(z.namelist()[0]) as raw:
        header=None if raw.read(1).isdigit() else 0
    a=pd.read_csv(f,header=header)
    a.index=pd.to_datetime(a.iloc[:,0],unit='ms')
    if 'fundingRate' in str(f):
        raw=a.index
        a.index=raw.round('h')
        if max(abs(raw-a.index))>pd.Timedelta('60s'):
            raise ValueError(f)
        return a.iloc[:,1:3].set_axis(['interval','rate'],axis=1)
    return a.iloc[:,1:6].set_axis(['o','h','l','c','v'],axis=1)

def series(files,s,bar,ms):
    a=pd.concat(read(files[name]) for m in ms for name in ([f"{s}USDT-{bar}-{m}-{i:02}.zip" for i in range(1,32)] if m=="2026-12" and bar!="fundingRate" else [f"{s}USDT-{bar}-{m}.zip"]))
    start=pd.Timestamp(ms[0]+'-01')
    end=pd.Timestamp(ms[-1]+'-01')+pd.offsets.MonthBegin()
    if not np.isfinite(a).all().all():
        raise ValueError(s)
    if bar=='fundingRate':
        if a.index[0]!=start or not (a.index.to_series().diff().iloc[1:]==pd.to_timedelta(a.interval.iloc[1:],unit='h')).all() or a.index[-1]+pd.Timedelta(hours=int(a.interval.iloc[-1]))<end:
            raise ValueError(('funding',s))
    elif not a.index.equals(pd.date_range(start,end,freq={'1m':'min','15m':'15min','1d':'D'}[bar],inclusive='left')) or a.l.min()<=0 or a.v.min()<0:
        raise ValueError((s,bar))
    return a

def residual(x,y):
    a,b=[z[1:97]/z[:96]-1 for z in (x,y)]
    if not np.var(b)>0:
        raise ValueError('flat BTC')
    beta=np.mean((a-a.mean())*(b-b.mean()))/np.var(b)
    return x[-1]/x[-5]-1-beta*(y[-1]/y[-5]-1)

def scan(files,o,s,y,ref=None):
    ms=[f'{y}-{m:02}' for m in range(1,13 if s=='ALGO' else 12)]
    months=[f'{y-1}-12']+ms
    btc=series(files,'BTC','15m',months).c
    a=series(files,s,'1m',months)
    rates=series(files,s,'fundingRate',ms)
    funding=rates.rate*a.o.loc[rates.index]
    bars=a.resample('15min').agg(dict(o='first',h='max',l='min',c='last',v='sum'))
    prev=o.shift().rolling(20)
    regime=(o>prev.max()).astype(int)-(o<prev.min()).astype(int)
    regime=regime.loc[months[0]:].replace(0,np.nan).ffill().fillna(0)
    warm=o>o.rolling(200).mean()
    b=bars.shift()
    vol=b.v/b.v.shift().rolling(96).median()
    for side in [1,-1]:
        event=((b.h>=1.02*bars.o.shift(4))&(b.c<b.o)&(b.c<=.995*b.h) if side==1 else
               (b.l<=.98*bars.o.shift(4))&(b.c>b.o)&(b.c>=1.005*b.l))
        free=pd.Timestamp(ms[0]+'-01')
        for t in bars.index[event&(vol>=1.5)]:
            if t<free or t>bars.index[-11]:
                continue
            free=t+pd.Timedelta('120min')
            prior=t-pd.Timedelta('1ns')
            if regime.asof(prior)!=side or warm.asof(prior)!=(side==1):
                continue
            i=bars.index.get_loc(t)
            x,z=[p.iloc[i-101:i].to_numpy() for p in (bars.c,btc)]
            r=residual(x,z)
            if ref and abs(ref(x.tolist(),z.tolist())-r)>1e-10:
                raise ValueError('reference')
            start=t+pd.Timedelta('1min')
            end=start+pd.Timedelta('120min')
            paid=funding[(funding.index>start)&(funding.index<=end)]
            if len(paid)>1 or min(a.v.loc[start],a.v.loc[end])<=0:
                raise ValueError(start)
            yield dict(symbol=s,side=side,start=start,vol=vol.at[t],opening=a.o.at[start],
                       paid=paid.sum(),fund_at=paid.index[0] if len(paid) else None,residual=r,selected=r*side<0)

def archives():
    from dec import daily
    yield from (k for k in keys() if not (k.endswith("2026-12.zip") and "klines" in k))
    yield from daily()

def run(ref=None):
    files=collect(archives())
    o=series(files,'BTC','1d',[f'{y}-{m:02}' for y in range(2021,2027) for m in range(1,13)]).o
    rows=[]
    for s in ['ALGO']+coins:
        for y in (range(2022,2027) if s=='ALGO' else [2026]):
            rows.extend(scan(files,o,s,y,ref))
    a=pd.DataFrame(rows)
    if a.duplicated(['symbol','start']).any():
        raise ValueError('duplicate')
    old=a.query("symbol=='ALGO' and side==1 and selected and start.dt.month!=12",engine='python')
    if len(old)!=41:
        raise ValueError('baseline')
    a.to_csv('signals.csv',index=False,float_format='%.15g')
    print(a.groupby(['symbol','side']).selected.agg(['size','sum']))
if __name__=='__main__':
    run()
