from pathlib import Path
import pandas as pd,numpy as np
half='2024-07-03 2024-11-29 2024-12-24 2025-07-03'.split()
def rth(a):
    a=a.sort_index().between_time('09:30','15:59').loc['2024-06-03':'2025-10-21']
    a=a[~a.index.strftime('%Y-%m-%d').isin(half)|(a.index.hour<13)]
    assert a.index.is_unique and a.index.year.max()<2027
    return a
b=rth(pd.concat([pd.read_csv(str(n//12)+'_'+str(n%12+1).zfill(2)+'_SPY_1M.csv',index_col=0,parse_dates=True) for n in range(2024*12+5,2025*12+10)]))
a=rth(pd.read_csv('../SPY1.csv',index_col=0,parse_dates=True))
print(len(a),len(b),a.index.difference(b.index)[:10],b.index.difference(a.index)[:10])
print('RTH sessions',len(set(a.index.date)))
print('Open==Close', (b.open==b.close).sum(), 'median absolute open difference',abs(a.open-b.open).median(),'max absolute open difference',abs(a.open-b.open).max())
print('invalid',((b.high<b[['open','close']].max(axis=1))|(b.low>b[['open','close']].min(axis=1))).sum())
rows=[]
def replay(df, sym):
    assert df.index.is_unique and df.index.is_monotonic_increasing and df.index.max().year<=2026 and not df.isna().any().any()
    df=df[~df.index.strftime('%Y-%m-%d').isin(half)|(df.index.hour<13)]
    bars=df.resample('5min').agg(dict(open='first',high='max',low='min',close='last',volume='sum')).dropna()
    assert len(bars)*5==len(df)
    bars['trend']=np.sign(bars.close.ewm(span=8,adjust=False).mean()-bars.close.ewm(span=21,adjust=False).mean())
    bars=bars.drop(columns='volume')
    history=[]
    minute=df[['open','high','low','close']].to_numpy().reshape(-1,5,4)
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
            if i<=busy:
                pending.clear()
                continue
            prev=a[i-1,3] if i else o
            signals=[]
            for x,b in list(pending.items()):
                if i-b[1]>6:del pending[x]
                elif (c-x)*b[0]<0:
                    del pending[x]
                    if (c-o)*b[0]<0:signals.append((x,b[1]))
            for x in levels:
                if (prev-x)*s<=0<(c-x)*s:
                    pending[x]=(s,i)
            if not signals:continue
            s=np.sign(c-o)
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
            busy=i+1+k//5
            gross=(price-entry)*s*qty
            cost=(entry+price)*qty*.0001
            rows.append(dict(symbol=sym,mode='JB02_raw',side='Long' if s>0 else 'Short',breakout=g.index[bi],level=x,entrytime=g.index[i+1],entry=entry,qty=qty,stop=stop,target=target,exitminute=g.index[busy]+pd.Timedelta(minutes=k%5),exit=price,reason=why,gross=gross,cost=cost,net=gross-cost,double=gross-2*cost))

assert a.index.equals(b.index)
for x,name in [(a,'TAQ'),(b,'SPY2')]:
    replay(x,name)
d=pd.DataFrame(rows)
d.to_csv('replay.csv',index=False)
for n,g in d.groupby('symbol'):
    eq=np.r_[1000,1000+g.net.cumsum()]
    print(n,len(g),g.gross.sum(),g.net.sum(),g.double.sum(),g.net.sum()-g.net.nlargest(5).sum(),100*(eq/np.maximum.accumulate(eq)-1).min())
    print(g.groupby(g.entrytime.dt.year).net.agg(['size','sum']))
t=d[d.symbol.eq('TAQ')&d.reason.ne('Ende')].copy()
h=b.loc[t.exitminute,'high'].to_numpy()
l=b.loc[t.exitminute,'low'].to_numpy()
t['level_tested']=np.where(t.reason.eq('Ziel'),t.target,t.stop)
t['high2']=h
t['low2']=l
up=t.side.eq('Long')==t.reason.eq('Ziel')
t['confirmed']=np.where(up,h>=t.level_tested,l<=t.level_tested)
t['confirmed_1cent']=np.where(up,h>=t.level_tested-.01,l<=t.level_tested+.01)
print(t.groupby('reason').agg(tests=('confirmed','size'),conf=('confirmed','sum'),conf_1cent=('confirmed_1cent','sum')))
t.to_csv('touches.csv',index=False)
