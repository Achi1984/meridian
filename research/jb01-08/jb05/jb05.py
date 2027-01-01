"""JB05. Run from this directory. Input is a public SPY CSV, see README."""
import pandas as pd, numpy as np
from pathlib import Path
src=Path('SPY.csv')
if not src.exists():
    src=Path("5min_data_SPY_2015_to_2024.csv")
df=pd.read_csv(src,header=None,names=['timestamp','open','high','low','close','volume'],dtype={'timestamp':str})
df=df[df.timestamp.between('2022-11-01','2024-05-01',inclusive='left')].copy()
df.index=pd.to_datetime(df.pop('timestamp'))
assert df.index.is_unique and df.index.is_monotonic_increasing and not df.isna().any().any()
df=df.astype(float)
assert (df.high>=df.low).all() and (df.low>0).all()
pm=df.between_time('04:00','09:25')
premarket=pm.groupby(pm.index.date).agg(H=('high','max'),L=('low','min'),N=('close','size'))
bars=df.between_time('09:30','15:55').drop(columns='volume')
half=['2022-11-25','2023-07-03','2023-11-24']
bars=bars[~bars.index.strftime('%Y-%m-%d').isin(half)|(bars.index.hour<13)]
assert all(len(g)==(42 if str(d) in half else 78) for d,g in bars.groupby(bars.index.date))
assert ((bars.index.minute%5)==0).all() and ((pm.index.minute%5)==0).all()
bars['trend']=np.sign(bars.close.ewm(span=8,adjust=False).mean()-bars.close.ewm(span=21,adjust=False).mean())
rows=[]
def test(include_pm):
    sym='SPY'
    history=[]
    for date,g in bars.groupby(bars.index.date):
        levels=sorted(set(v for pair in history[-5:] for v in pair))
        history.append((g.high.max(),g.low.min()))
        if date.year<2023:continue
        p=premarket.loc[date]
        if include_pm:levels=sorted(set(levels+[p.H,p.L]))
        assert len(history)>5 and 60<=p.N<=66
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
            for k,(op,hi,lo,cl) in enumerate(a[i+1:,:4]):
                price,why=cl,'Ende'
                if (op-stop)*s<=0:price,why=op,'Stopp';break
                if (op-target)*s>=0:price,why=target,'Ziel';break
                if (lo<=stop if s>0 else hi>=stop):price,why=stop,'Stopp';break
                if (hi>=target if s>0 else lo<=target):price,why=target,'Ziel';break
            busy=i+1+k
            gross=(price-entry)*s*qty
            cost=(entry+price)*qty*.0001
            rows.append(dict(symbol=sym,mode='JB05' if include_pm else 'JB00',pm_bars=p.N,pm_entry=include_pm and x in [p.H,p.L],pm_target=include_pm and target in [p.H,p.L],side='Long' if s>0 else 'Short',breakout=g.index[bi],level=x,entrytime=g.index[i+1],entry=entry,qty=qty,stop=stop,target=target,exitbar=g.index[busy],exit=price,reason=why,gross=gross,cost=cost,net=gross-cost,double=gross-2*cost))
for flag in (False,True):test(flag)
d=pd.DataFrame(rows)
assert (d.entrytime>d.breakout).all() and (d.entrytime<=d.exitbar).all()
assert (d.breakout.dt.date==d.exitbar.dt.date).all()
d.to_csv('jb05_trades.csv',index=False,float_format='%.8f')
def stats(g):
    n=g.net
    eq=np.r_[1000,1000+n.cumsum()]
    return pd.Series(dict(trades=len(g),win=100*(n>0).mean(),gross=g.gross.sum(),net=n.sum(),double=g.double.sum(),dd=100*(eq/np.maximum.accumulate(eq)-1).min(),ex5=n.sum()-n.nlargest(5).sum()))
out=[]
for sample,sub in [('full66',d[d.pm_bars==66]),('all',d)]:
    for label,x in [('total',sub),('2023',sub[sub.entrytime.dt.year==2023]),('2024',sub[sub.entrytime.dt.year==2024]),('Long',sub[sub.side=='Long']),('Short',sub[sub.side=='Short'])]:
        for mode,group in x.groupby('mode'):
            out.append(dict(sample=sample,group=label,mode=mode,**stats(group)))
summary=pd.DataFrame(out).round(4)
print(summary.to_string(index=False))
summary.to_csv('jb05_results.csv',index=False)
