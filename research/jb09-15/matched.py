"""JB10. Fixed-entry event study. No portfolio interpretation."""
import pandas as pd,numpy as np
from hashlib import sha256
for l in open('Daten.sha256'):
    h,p=l.split()
    if sha256(open(p,'rb').read()).hexdigest()!=h:raise ValueError(p)
d=pd.read_csv('Journal.csv',parse_dates=['entrytime','exitminute'])
out=[]
half='2024-07-03 2024-11-29 2024-12-24 2025-07-03 2025-11-28 2025-12-24'.split()
def replay(t,path,raw):
    s=1 if t.side=='Long' else -1
    for j,(o,h,l,c) in enumerate(path):
        if not raw:h,l=max(o,c),min(o,c)
        if (o-t.stop)*s<=0:price,reason=o,'Stopp';break
        if (o-t.target)*s>=0:price,reason=t.target,'Ziel';break
        if (l<=t.stop if s>0 else h>=t.stop):price,reason=t.stop,'Stopp';break
        if (h>=t.target if s>0 else l<=t.target):price,reason=t.target,'Ziel';break
    else:price,reason=c,'Ende'
    return t.entrytime+pd.Timedelta(minutes=j),reason,(s*(price-t.entry)-.0001*(price+t.entry))*t.qty
for sym in ('SPY','QQQ'):
    f=pd.read_csv(sym+'1.csv',index_col=0,parse_dates=True)
    f=f[~f.index.strftime('%Y-%m-%d').isin(half)|(f.index.hour<13)]
    assert f.index.max().year<2027
    paths={k:g[['open','high','low','close']].values for k,g in f.groupby(f.index.date)}
    for t in d[(d.symbol==sym)&d['mode'].isin(['JB02','JB02_raw'])].itertuples():
        path=paths[t.entrytime.date()][t.entrytime.hour*60+t.entrytime.minute-570:]
        assert abs(path[0,0]-t.entry)<1e-8
        a,b=[replay(t,path,x) for x in (True,False)]
        base=a if t.mode.endswith('raw') else b
        assert base[:2]==(t.exitminute,t.reason) and abs(base[2]-t.net)<1e-7
        out.append([sym,t.mode,t.entrytime,t.side,t.entry,t.stop,t.target,t.qty,*a,*b,a[2]-b[2],int(a[1]=='Ziel' and b[1]!='Ziel')])
r=pd.DataFrame(out,columns='symbol cohort entrytime side entry stop target qty raw_time raw_reason raw_net sample_time sample_reason sample_net delta lost_target'.split())
r.to_csv('pairs.csv',index=False)
v=r.groupby(['symbol','cohort']).agg(n=('entry','size'),raw=('raw_net','sum'),sample=('sample_net','sum'),delta=('delta','sum'),lost_targets=('lost_target','sum'))
print(v);v.to_csv('pairs_summary.csv')
from pathlib import Path
src=Path('second')
files=sorted(src.glob('20*_SPY_1M.csv'))
if len(files)!=17:raise ValueError('17 SPY2 files required')
f=pd.concat([pd.read_csv(x,index_col=0,parse_dates=True) for x in files]).sort_index().between_time('09:30','15:59').loc['2024-06-03':'2025-10-21']
f=f[~f.index.strftime('%Y-%m-%d').isin(half)|(f.index.hour<13)]
assert len(f)==135000 and f.index.is_unique
paths={k:g[['open','high','low','close']].values for k,g in f.groupby(f.index.date)}
extra=[]
for t in d[(d.symbol=='SPY')&(d['mode']=='JB02_raw')&(d.entrytime<'2025-10-22')].itertuples():
    path=paths[t.entrytime.date()][t.entrytime.hour*60+t.entrytime.minute-570:]
    x=replay(t,path,True)
    extra.append([t.entrytime,t.entry,path[0,0],t.reason,t.net,*x])
z=pd.DataFrame(extra,columns='entrytime entry open2 reason net time2 reason2 net2'.split())
assert len(z)==443
print(z[['net','net2']].sum())
z.to_csv('second/paired_exits.csv',index=False)
