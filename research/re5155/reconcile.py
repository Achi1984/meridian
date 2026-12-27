"""Reconcile signal times and entry opens against 15m archives, independent of scores."""
from study import bars,COINS,signals,ERAS
import sys
import pandas as pd
import numpy as np
sys.path.insert(0,'../re4145')
from data import data
from hashlib import sha256
from pathlib import Path

def verify():
    events=[]
    for c in COINS:
        ticks=bars(c,[])
        for era,(start,end) in ERAS.items():
            d=ticks.loc[(ticks.index>=start)&(ticks.index<end)]
            ids=signals(d,3)[0]
            m=data(c,start,end,[])
            old=m.close.to_numpy()
            chosen=[]
            free=0
            for i in range(5,len(m)-5):
                if i<free: continue
                w=old[i-5:i]
                if not np.isfinite(w).all() or w.argmin()>=w.argmax(): continue
                if round(w.max()*1e8)*100<=round(w.min()*1e8)*103: continue
                if not np.isfinite(old[i:i+6]).all(): continue
                chosen.append(i)
                free=i+5
            assert d.index[ids].equals(m.index[chosen])
            np.testing.assert_array_equal(d.o.values[ids+3],m.open.values[np.array(chosen)+1])
            events.extend((c,era,t) for t in d.index[ids])
    print(len(events),'matched signal times and entry prices')
    pd.DataFrame(events,columns=['coin','era','time']).to_csv('matched.csv',index=False)
    print(sha256(Path('matched.csv').read_bytes()).hexdigest())

if __name__=='__main__':
    verify()
