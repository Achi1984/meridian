"""Frozen V12.60 matrix. Append verified days, do not overwrite prior observations."""
import json
from pathlib import Path
import time
from icp import START, DAY, BAR, digest
from variants import compare

FIRST = (START-97*BAR)//DAY*DAY
END = START+30*DAY
COINS = ('BTC','ICP','ALGO')


def collect(load, old, cutoff):
    end = min(cutoff,END)
    previous = old['until'] if old else FIRST
    if old and (old['start'] != START or old['version']!='V12.60' or
                previous < START or previous > end or previous%BAR):
        raise ValueError('bad previous window')
    if end == previous:
        return old
    if end < START:
        # Probe availability at initialization only. No pre-start entries.
        for coin in COINS:
            load(coin+'-USDT-SWAP',FIRST,end)
        return None
    data = {}
    hashes = {}
    for coin in COINS:
        bars,rates,_,hours = load(coin+'-USDT-SWAP',FIRST,end)
        if (hours not in (1,2,4,8) or len(bars)*BAR!=end-FIRST or
                bars[0]['time']!=FIRST or bars[-1]['time']!=end-BAR or
                set(rates)!=set(range(FIRST,end,4*hours*BAR))):
            raise ValueError('coverage')
        def prefix(t):
            return digest([bars[:(t-FIRST)//BAR],{k:v for k,v in rates.items() if k<t}])
        if old and prefix(previous)!=old['hashes'][coin]:
            raise ValueError('revised observations '+coin)
        hashes[coin]=prefix(end)
        data[coin]=bars,rates
    results={c:compare(*data[c],data['BTC'][0],(START-FIRST)//BAR,(end-FIRST)//BAR)
             for c in ('ICP','ALGO')}
    return dict(version='V12.60',start=START,until=end,complete=end==END,
                hashes=hashes,results=results)


if __name__=='__main__':
    from transfer import _load
    path=Path('ledger/forward.json')
    old=json.loads(path.read_text()) if path.exists() else None
    cutoff=(int(time.time()*1000)-90000)//BAR*BAR
    if not old or (not old['complete'] and
                   (old['until']//DAY<cutoff//DAY or cutoff>=END)):
        result=collect(_load,old,cutoff)
        if result:
            Path('forward.json').write_text(json.dumps(result,sort_keys=True,allow_nan=False,indent=2)+'\n')
            print('Observed through',result['until'])
