from inputs220 import Path,sys,keys,collect
import pandas as pd
import numpy as np
sys.path.insert(0,str(Path('../btc201-210').resolve()))
from history import normalize,year
import transfer as tr

def tag(opens,starts,ref=None):
    avg=opens.rolling(200).mean()
    history=[(t.value//10**6,float(v)) for t,v in opens.items()]
    for t in starts:
        s=t-pd.Timedelta('1min')
        i=opens.index.searchsorted(s)-1
        if i<199 or s-opens.index[i]>pd.Timedelta('1D'):
            raise ValueError('incomplete history')
        warm=bool(opens.iloc[i]>avg.iloc[i])
        if ref and ref(history,s.value//10**6)!=warm:
            raise ValueError('phase mismatch')
        yield dict(day=opens.index[i],btc=opens.iloc[i],sma=avg.iloc[i],warm=warm)

def run(ref=None):
    files=normalize(collect(keys()))
    months=sorted(n[11:18] for n in files if n.startswith('BTCUSDT-1d-'))
    opens=tr.candles(files,months,'BTCUSDT','1d','1D').open
    tr.TICK['DOT']=.001
    rows=[]
    for y in range(2022,2027):
        for f in files.values():
            if hasattr(f,'seek'):
                f.seek(0)
        rows.extend(year(files,y,'DOT'))
    dot=pd.DataFrame(rows).query('state==1')
    def read(path):
        return pd.read_csv(path,parse_dates=['start'])
    old=read('../btc201-210/prices.csv').query("symbol=='DOT'")
    ix=['symbol','start','cost']
    def norm(a):
        return a.set_index(ix).sort_index()[['opening','limit','taker','maker']]
    pd.testing.assert_frame_equal(norm(dot[dot.start.dt.year==2026]),norm(old),rtol=1e-8,atol=1e-8)
    algo=read('../btc201-210/ledger.csv').query('state==1')
    later=read('../btc191-200/panel.csv').query("symbol=='ALGO'")
    new=pd.concat([algo,dot[dot.start.dt.year<2026]])[ix+['opening','limit','vol_ratio','taker','maker']]
    a=pd.concat([algo,later,dot])[ix].query('cost==1').drop(columns='cost').sort_values(['start','symbol']).reset_index(drop=True)
    if a.duplicated().any():
        raise ValueError('duplicates')
    a=pd.concat([a,pd.DataFrame(tag(opens,a.start,ref))],axis=1)
    if not ref:
        a.to_csv('phase.csv',index=False,float_format='%.12g')
        new.to_csv('new.csv',index=False,float_format='%.12g')
        a.groupby(['symbol',a.start.dt.year,'warm']).size().rename('signals').to_csv('counts.csv')
    return len(a)

if __name__=='__main__':
    print(run())
