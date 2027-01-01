"""Standard WT180 market data and Tardis day-one timestamps."""
import json
from sources import START,Path
from run import DAY,extension
from extra import _klines,SHIFT,index,f
def inputs():
    data=extension.load(2026,12)
    bars=data['bars']
    btc=data['btc']
    oi=data['oi']
    meta=data['sources']
    for i in range(2,9):
        t=START+i*DAY
        b,files,err=_klines('BTC',t)
        if err: raise RuntimeError(err)
        btc.extend(b[index(t)+k] for k in range(96))
        meta.update(files)
        _,o,files,err=f._daily(('SOL',t))
        if err:raise RuntimeError(err)
        oi.update({k+SHIFT-index(START-DAY):v for k,v in o.items()})
        meta.update(files)
    data['gaps']=list(data['gaps'])
    data['events']=sorted([t,d] for grp in data['events'].values() for t,d in grp)
    print('INPUT',len(bars),len(btc),len(oi),len(data['events']),sum(b is None for b in bars),len(data['rates']))
    Path('inputs.json').write_text(json.dumps(data,separators=(',',':')))
if __name__=='__main__':inputs()
