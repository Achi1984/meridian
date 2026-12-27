"""Recompute signals on integer ticks with Claude #2792; independently compound fills."""
import numpy as np
import pandas as pd
from data import COINS, PERIODS, data
from study import detect
from signals import signals

j=pd.read_csv('journal.csv',parse_dates=['entry','exit','signal'])
n=0
for era,start,end in PERIODS:
    for coin in COINS:
        frame=data(coin,start,end,[])
        actual=detect(frame.close)
        prices=[None if pd.isna(v) else round(v*10**8) for v in frame.close]
        for k,row in enumerate(actual):
            window=prices[k:k+5]
            if None in window:
                assert not row.any()
                continue
            assert tuple(row)==signals(window),(era,coin,k)
            n+=1
        for (_,fee,lag),part in j[(j.coin==coin)&(j.era==era)].groupby(['rule','bp','delay']):
            assert (part.entry-part.signal==pd.Timedelta(minutes=lag)).all()
            assert (part.exit-part.entry==pd.Timedelta(hours=1)).all()
            assert (part.signal.iloc[1:].values>=part.exit.iloc[:-1].values).all()
            ratio=frame.open.loc[part.exit].values/frame.open.loc[part.entry].values
            wealth=np.cumprod(ratio*(10000-fee)/(10000+fee))*1000/6
            np.testing.assert_allclose(wealth,part.pnl.cumsum()+1000/6,atol=1e-8,rtol=0)
print(n,'complete windows;',len(j),'closures')
