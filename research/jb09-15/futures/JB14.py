"""JB14 historical E-mini ES/NQ. RTH, 1 contract, no brokerage connection."""
from pathlib import Path
import pandas as pd
import numpy as np
from hashlib import sha256
SOURCES={'ES':'ES_1min_2026-06-07_2026-09-15_ibkr-ESU6.csv',
         'NQ':'NQ_1min_2026-01-01_2026-10-08_stitched.csv'}
TICK=.25
def load(s):
    f=Path(SOURCES[s])
    d=pd.read_csv(f if f.exists() else s+'.csv')
    d.index=pd.to_datetime(d.datetime,utc=True).dt.tz_convert('America/New_York').dt.tz_localize(None)
    d=d.loc['2026-06-22':'2026-09-04'].between_time('09:30','15:59')
    d=d[d.index.strftime('%Y-%m-%d')!='2026-07-03']
    assert len(d)==54*390 and d.index.is_unique and d.index.is_monotonic_increasing
    assert (d.groupby(d.index.date).size()==390).all() and (d.index.second==0).all()
    if s=='ES':assert d.contract.eq('ESU6').all()
    a=d[['open','high','low','close']]
    assert (a>0).all().all() and ((a%TICK)==0).all().all()
    assert (a.high==a.max(axis=1)).all() and (a.low==a.min(axis=1)).all()
    print(s,len(a),sha256(a.to_csv().encode()).hexdigest())
    return a
def exit_price(m,side,stop,target):
    for k,(o,h,l,c) in enumerate(m):
        if (o-stop)*side<=0:return k,o,'gap/stop'
        if (o-target)*side>=0:return k,target,'target'
        if (l<=stop if side>0 else h>=stop):return k,stop,'stop'
        if (h>=target if side>0 else l<=target):return k,target,'target'
    return k,c,'end'
def test(s,d):
    mult={'ES':50,'NQ':20}[s]
    bars=d.resample('5min').agg(dict(open='first',high='max',low='min',close='last')).dropna()
    bars['trend']=np.sign(bars.close.ewm(span=8,adjust=False).mean()-bars.close.ewm(span=21,adjust=False).mean())
    hist=[]
    for day,g in bars.groupby(bars.index.date):
        levels=sorted(set(v for pair in hist[-5:] for v in pair))
        hist.append((g.high.max(),g.low.min()))
        if len(hist)<=5:continue
        pending={}
        a=g.to_numpy()
        m=d.loc[str(day)].to_numpy()
        busy=-1
        for i,(o,h,l,c,trend) in enumerate(a[:-1]):
            if i<=busy:continue
            prev=a[i-1,3] if i else o
            signals=[]
            for x,(sign,b) in list(pending.items()):
                if i-b>6:del pending[x]
                elif (c-x)*sign<0:
                    del pending[x]
                    if (c-o)*sign<0:signals.append((x,b))
            for x in levels:
                if (prev-x)*trend<=0<(c-x)*trend:pending[x]=(trend,i)
            if not signals:continue
            side=np.sign(c-o)
            x,bi=min(signals,key=lambda z:abs(c-z[0]))
            targets=[v for v in levels if (v-c)*side>0]
            if not targets:continue
            target=min(targets,key=lambda v:abs(c-v))
            stop=l-TICK if side>0 else h+TICK
            entry=a[i+1,0]
            if (entry-stop)*side<=0 or (entry-x)*side<=0 or (target-entry)*side<=0:continue
            pending.clear()
            k,px,why=exit_price(m[5*(i+1):],side,stop,target)
            busy=i+1+k//5
            gross=(px-entry)*side*mult
            cost=2*(2.5+TICK*mult)
            yield dict(symbol=s,side='long' if side>0 else 'short',breakout=g.index[bi],level=x,entrytime=g.index[i+1],entry=entry,stop=stop,target=target,exitminute=g.index[i+1]+pd.Timedelta(minutes=k),exit=px,reason=why,gross=gross,cost=cost,net=gross-cost,double=gross-2*cost)
def stats(g):
    n=g.net
    eq=np.r_[0,n.cumsum()]
    return pd.Series(dict(trades=len(g),win=100*(n>0).mean(),gross=g.gross.sum(),net=n.sum(),double=g.double.sum(),dd_usd=(eq-np.maximum.accumulate(eq)).min(),ex5=n.sum()-n.nlargest(5).sum()))
if __name__=='__main__':
    assert exit_price([(10,11,9,10)],1,9,11)==(0,9,'stop')
    assert exit_price([(10,11,9,10)],-1,11,9)==(0,11,'stop')
    assert exit_price([(8,11,7,10)],1,9,11)==(0,8,'gap/stop')
    d=pd.DataFrame([row for s in SOURCES for row in test(s,load(s))])
    assert (d.entrytime>d.breakout).all() and (d.exitminute>=d.entrytime).all()
    assert all((g.entrytime.iloc[1:].values>g.exitminute.iloc[:-1].values).all() for _,g in d.groupby('symbol'))
    d.to_csv('JB14_journal.csv',index=False)
    for name,keys in [('summary',['symbol']),('sides',['symbol','side'])]:
        r=d.groupby(keys)[['gross','net','double']].apply(stats)
        r.to_csv('JB14_'+name+'.csv')
        print(r.to_string())
