"""Independent reconstruction from one-minute bars, without live connections."""
import numpy as np
import pandas as pd
from replaydata import load
from detector import Detector,STEP,DAY


def inputs(year):
    day=load(year,'BTC').open.iloc[::288].loc[f'{year-1}-11-11':]
    m=load(year,'ALGO')
    bars=m.resample('15min').agg(dict(open='first',high='max',low='min',close='last',volume='sum'))
    return day,m,bars,load(year,'funding')


def scan(year,daily,bars):
    start=int(pd.Timestamp(year,1,1,tz='UTC').timestamp())
    stream=Detector(start)
    events=[]
    states=[]
    it=iter(daily.items())
    t,p=next(it)
    for stamp,o,h,l,c,v in bars.itertuples():
        close=int(stamp.value//10**9)+STEP
        while t is not None and t.value//10**9<close:
            states.append(stream.btc(t.value//10**9,p))
            t,p=next(it,(None,None))
        event=stream.close(close,o,h,l,c,v,received=close)
        if event is not None:
            events.append(event)
    return events,states


def trades(year,daily,m,bars,rates):
    events,_=scan(year,daily,bars)
    d=pd.DataFrame(events)
    d.time=pd.to_datetime(d.time,unit='s')
    d['entry']=pd.to_datetime(d.pop('model_time'),unit='s')
    d['exit']=d.entry+pd.Timedelta(minutes=120)
    # Identical month-end coverage to BTC20 including the 30-minute stress arm.
    d=d[d.time+pd.Timedelta(minutes=150)<=m.index[-1]].copy()
    for side in ['entry','exit']:
        if (m.volume.loc[d[side]]<=0).any():
            raise ValueError('empty fill minute')
        d[side+'_px']=m.open.loc[d[side]].values
    funding=[]
    for a,b in zip(d.entry,d.exit):
        times=rates.index[(rates.index>a)&(rates.index<=b)]
        funding.append(sum(m.open[t]*rates[t] for t in times))
    d['funding']=funding
    for bp in (7,14):
        fee=(d.entry_px+d.exit_px)*bp/10000
        d[f'r{bp}']=(d.exit_px-d.entry_px-d.funding-fee)/d.entry_px
    return d


def check(d):
    original=pd.read_csv('../btc11-20/algo.csv',parse_dates=['time'])
    pd.testing.assert_frame_equal(d[['time','state']],original[['time','state']])
    approved=pd.read_csv('../qt161-180/fast.csv',parse_dates=['time']).query('delay==1')
    for col in ('r7','r14'):
        np.testing.assert_allclose(d[d.eligible][col],approved[col],rtol=0,atol=1e-11)


def evaluate(d,year):
    for name,g in [('all',d),('up',d[d.eligible])]:
        for bp in (7,14):
            r=g[f'r{bp}'].to_numpy()
            path=np.r_[1.,np.cumprod(1+r)]
            yield dict(year=year,arm=name,bp=bp,n=len(g),pct=100*(path[-1]-1),
                       max_dd=100*max(1-path/np.maximum.accumulate(path)))


if __name__=='__main__':
    out=[]
    for y in (2024,2026):
        d=trades(y,*inputs(y))
        if y==2026:
            check(d)
        out.extend(evaluate(d,y))
        d.to_csv(f'replay{y}.csv',index=False,float_format='%.12g')
    pd.DataFrame(out).to_csv('replay.csv',index=False,float_format='%.10g')
