import pandas as pd, numpy as np
from pathlib import Path
half='2024-07-03 2024-11-29 2024-12-24 2025-07-03 2025-11-28 2025-12-24'.split()
rows=[]
def features(b):
    def w(x):return x.ewm(alpha=1/14,adjust=False,min_periods=14).mean()
    def tr(g):
        p=g.close.shift()
        return w(pd.concat([g.high-g.low,(g.high-p).abs(),(g.low-p).abs()],axis=1).max(axis=1))
    b['atr']=tr(b)
    b['volok']=b.volume>b.volume.shift().rolling(20).mean()
    for n in (3,12,48):
        gid=b.groupby(b.index.date).cumcount()//n
        t=b.groupby([b.index.date,gid]).agg(dict(high='max',low='min',close='last',volume='sum'))
        t.index=b.groupby([b.index.date,gid]).tail(1).index
        def ema(n):return t.close.ewm(span=n,adjust=False,min_periods=n).mean()
        up=t.high.diff()
        dn=-t.low.diff()
        plus=w(up.where((up>dn)&(up>0),0))
        minus=w(dn.where((dn>up)&(dn>0),0))
        adx=w(100*(plus-minus).abs()/(plus+minus))
        def sync(x):return x.reindex(b.index,method='ffill')
        if n==3:
            vol=sync(t.volume/t.volume.shift().rolling(20).mean())
            dist=sync((t.close-ema(20)).abs()/tr(t))
            fast=sync(np.sign(ema(8)-ema(21)))
        if n==12:
            expansion=(vol>=1.30)&(sync(adx)>=20)&(dist>=.45)
            hour=sync(np.sign(ema(20)-ema(50)))
            b['confirm']=((fast==b.trend)&(sync(np.sign(ema(8)-ema(21)))==b.trend))
        if n==48:
            b['regime']=hour.where((~expansion)&(sync(adx)>=20)&(sync(np.sign(ema(20)-ema(50)))==hour),0)
    return b.drop(columns='volume')

def test(sym,mode,raw=False):
    df=pd.read_csv(sym+'1.csv',index_col=0,parse_dates=True)
    assert df.index.is_unique and df.index.is_monotonic_increasing and df.index.max().year<=2026 and not df.isna().any().any()
    df=df[~df.index.strftime('%Y-%m-%d').isin(half)|(df.index.hour<13)]
    if not raw:
        df['high']=df[['open','close']].max(axis=1)
        df['low']=df[['open','close']].min(axis=1)
    bars=df.resample('5min').agg(dict(open='first',high='max',low='min',close='last',volume='sum')).dropna()
    assert len(bars)*5==len(df)
    bars['trend']=np.sign(bars.close.ewm(span=8,adjust=False).mean()-bars.close.ewm(span=21,adjust=False).mean())
    vols=bars.volume.copy()
    bars=features(bars)
    history=[]
    minute=df[['open','high','low','close']].to_numpy().reshape(-1,5,4)
    if raw=='snapshot_exit':
        minute[:,:,1]=np.maximum(minute[:,:,0],minute[:,:,3])
        minute[:,:,2]=np.minimum(minute[:,:,0],minute[:,:,3])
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
        for i,(o,h,l,c,s,atr,volok,confirm,regime) in enumerate(a[:-1]):
            if i<=busy or (not s and mode not in ('JB02','JB12','JB13')):
                pending.clear()
                continue
            prev=a[i-1,3] if i else o
            signals=[]
            for x,b in list(pending.items()):
                if mode in ('JB02','JB12','JB13'):
                    if i-b[1]>6:del pending[x]
                    elif (c-x)*b[0]<0:
                        del pending[x]
                        if (c-o)*b[0]<0:signals.append((x,b[1]))
                    continue
                if s!=b[0] or i-b[1]>6 or (c-x)*s<=0:
                    del pending[x]
                elif l<=x<=h:
                    del pending[x]
                    if (c-o)*s>0:signals.append((x,b[1]))
            for x in levels:
                if (prev-x)*s<=0<(c-x)*s:
                    if mode=="JB01" and not volok:continue
                    else:pending[x]=(s,i)
            if not signals:continue
            if mode in ('JB02','JB12','JB13'):s=np.sign(c-o)
            if mode=='JB04' and not confirm:continue
            if mode=='JB08' and not regime:continue
            x,bi=min(signals,key=lambda z:abs(c-z[0]))
            if mode=='JB12' and not (a[bi,6] and vols.at[g.index[i]]<vols.at[g.index[bi]]):continue
            if mode=='JB13' and regime!=s:continue
            targets=[v for v in levels if (v-c)*s>0]
            if not targets:continue
            target=min(targets,key=lambda v:abs(c-v))
            stop=l-.01 if s>0 else h+.01
            entry=a[i+1,0]
            if (entry-stop)*s<=0 or (entry-x)*s<=0 or (target-entry)*s<=0:continue
            if mode=='JB03':stop=entry-s*max(atr,abs(entry-stop))
            if mode=='JB06' and abs(target-entry)<3*abs(entry-stop):continue
            qty=min(1000/entry,5/abs(entry-stop))
            pending.clear()
            for k,(op,hi,lo,cl) in enumerate(m[i+1:].reshape(-1,4)):
                price,why=cl,'Ende'
                if (op-stop)*s<=0:price,why=op,'Stopp';break
                if (op-target)*s>=0:price,why=target,'Ziel';break
                if (lo<=stop if s>0 else hi>=stop):price,why=stop,'Stopp';break
                if (hi>=target if s>0 else lo<=target):price,why=target,'Ziel';break
            busy=i+1+k//5
            gross=(price-entry)*s*qty
            cost=(entry+price)*qty*.0001
            rows.append(dict(symbol=sym,mode=mode+('_raw_snapshot_exit' if raw=='snapshot_exit' else '_raw' if raw else ''),side='Long' if s>0 else 'Short',breakout=g.index[bi],level=x,entrytime=g.index[i+1],entry=entry,qty=qty,stop=stop,target=target,exitminute=g.index[busy]+pd.Timedelta(minutes=k%5),exit=price,reason=why,gross=gross,cost=cost,net=gross-cost,double=gross-2*cost))

for sym in ['SPY','QQQ']:
    for mode in ['JB02','JB12','JB13']:
        test(sym,mode)
d=pd.DataFrame(rows)
d.to_csv('variants.csv',index=False)

def stats(g):
    n=g.net
    eq=np.r_[1000,1000+n.cumsum()]
    return pd.Series(dict(trades=len(g),win=100*(n>0).mean(),gross=g.gross.sum(),net=n.sum(),double=g.double.sum(),dd=100*(eq/np.maximum.accumulate(eq)-1).min(),ex5=n.sum()-n.nlargest(5).sum()))

for tag,by in [('summary',[]),('side',['side']),('year',['year'])]:
    v=d.assign(year=d.entrytime.dt.year).groupby(['symbol','mode']+by)[['gross','net','double']].apply(stats)
    v.to_csv('variants_'+tag+'.csv')
    if not by:print(v.round(3))
