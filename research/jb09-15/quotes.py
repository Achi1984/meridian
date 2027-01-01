"""JB09. Per-event check of a complete, time ordered NBBO update stream.
Not an order router. Timezone America/New_York, no timezone suffix. Sizes in shares.
Assumes full updates including a session-end snapshot. A hit is not a guaranteed fill.
"""
import pandas as pd,numpy as np
from pathlib import Path
from types import SimpleNamespace
def event(t,q,end):
    start=t.entrytime
    if start.year>=2027 or end.year>=2027 or start.date()!=end.date() or start>=end:raise ValueError('session')
    if not q.index.is_monotonic_increasing or q.index.has_duplicates:raise ValueError('order')
    if q.empty or q.index[0]>start or q.index[-1]<end:return 'coverage',None,None
    if not (np.isfinite(q.values).all() and (q>0).all().all() and (q.ask>=q.bid).all()):raise ValueError('quote')
    q=q.loc[start:end]
    if q.empty or q.index[0]-start>pd.Timedelta(seconds=1):return 'late',None,None
    s=1 if t.side=='Long' else -1
    entry=q.ask.iloc[0] if s==1 else q.bid.iloc[0]
    if (q.ask_size if s==1 else q.bid_size).iloc[0]<t.qty:return 'entry_size',None,None
    if min((entry-t.stop)*s,(entry-t.level)*s,(t.target-entry)*s)<=0:return 'gap',None,None
    for v in q.itertuples():
        px,size=(v.bid,v.bid_size) if s==1 else (v.ask,v.ask_size)
        if (px-t.stop)*s<=0:reason='stop';break
        if (px-t.target)*s>=0:reason='target';break
    else:reason='close'
    if size<t.qty:return 'exit_size',entry,None
    return reason,entry,px
def checks():
    idx=pd.date_range('2025-01-02 10:00',periods=3,freq='s')
    t=SimpleNamespace(entrytime=idx[0],qty=2,side='Long',level=99,stop=98,target=101)
    q=pd.DataFrame([[100,100.01,5,5],[100.99,101.01,5,5],[101,101.02,5,5]],columns=['bid','ask','bid_size','ask_size'],index=idx)
    assert event(t,q,idx[-1])==('target',100.01,101)
    assert event(t,q,idx[1])[0]=='close'
    assert event(t,q.iloc[1:],idx[-1])[0]=='coverage'
    q.iloc[1,0]=97
    assert event(t,q,idx[-1])==('stop',100.01,97)
    q.iloc[0,3]=1
    assert event(t,q,idx[-1])[0]=='entry_size'
    t.side='Short';t.level=100.5;t.stop=102;t.target=99
    q.iloc[1,:2]=[98,99]
    assert event(t,q,idx[-1])==('target',100,99)
    q.iloc[1,3]=1
    assert event(t,q,idx[-1])[0]=='exit_size'
    print('7 synthetic checks passed')
if __name__=='__main__':
    checks()
    d=pd.read_csv('Journal.csv',parse_dates=['entrytime']).query('mode=="JB02_raw"')
    results=[]
    for (sym,date),g in d.groupby(['symbol',d.entrytime.dt.date]):
        file=Path('nbbo')/f'{sym}_{date}.csv'
        if date.year>=2027:raise ValueError('reserved')
        short=str(date) in '2024-07-03 2024-11-29 2024-12-24 2025-07-03 2025-11-28 2025-12-24'.split()
        end=pd.Timestamp(date)+pd.Timedelta(hours=13 if short else 16)-pd.Timedelta(milliseconds=1)
        if file.exists():
            q=pd.read_csv(file,index_col='timestamp',parse_dates=True)[['bid','ask','bid_size','ask_size']]
            if not (q.index.date==date).all():raise ValueError('date')
        for t in g.itertuples():
            r=event(t,q,end) if file.exists() else ('missing',None,None)
            results.append((sym,t.entrytime,*r))
    z=pd.DataFrame(results,columns='symbol entrytime status entry exit'.split())
    z.to_csv('quote_coverage.csv',index=False)
    print(z.groupby(['symbol','status']).size())
