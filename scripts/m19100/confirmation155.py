"""M19.155. Two independently timed confirmations from fully closed quarters."""
import json
import math
from pathlib import Path
import numpy as np
from history import guard, M
from transfer120 import SYMBOLS, START, END, STEP
from signals140 import confirmed
from features135 import _index, _bars


def _flags(row, bars, okx, market):
    t,k,price = row['t'],row['first'],row['price']
    i = _index(t)
    if k not in (None,60,120,180) or not 0<price<math.inf:
        raise ValueError('invalid checkpoint')
    last = t+max(k or 0,120)*M
    guard(last)
    if last>END:
        raise ValueError('coverage')
    strong = False
    if k is not None:
        j = i+k//15
        a,b = bars['close'][j-3],bars['close'][j-1]
        volume,buy = bars['volume'][j-2:j],bars['buy'][j-2:j]
        if (not (0<a<math.inf and 0<b<math.inf) or len(volume)!=2 or len(buy)!=2
                or any(not 0<=x<=y<math.inf for x,y in zip(buy,volume))):
            raise ValueError('invalid pressure')
        strong = bool(b>a and math.fsum(buy)>.5*math.fsum(volume))
    close = okx[i+7]['close']
    if not 0<close<math.inf:
        raise ValueError('invalid OKX close')
    return strong, bool(confirmed(t,120,market) and close>price)


def enrich(root,rows):
    guard(END)
    root = Path(root)
    market = {s:_bars(root,s)['close'] for s in ('BTC','ETH')}
    by_symbol = {}
    for row in rows:
        if row['coin'] not in SYMBOLS:
            raise ValueError('unknown coin')
        by_symbol.setdefault(row['coin'],[]).append(row)
    for symbol,batch in by_symbol.items():
        folder=root/('m193' if symbol=='ETH' else 'm195transfer')
        okx=json.loads((folder/f'{symbol}.json').read_bytes())['bars']
        grid=np.arange(START,END,STEP)
        with np.load(folder/f'{symbol}_perp.npz',allow_pickle=False) as data:
            if not np.array_equal(data['time'],grid) or not np.array_equal([b['time'] for b in okx],grid):
                raise ValueError('grid')
            bars={k:data[k] for k in ('close','volume','buy')}
            if any(col.shape!=grid.shape for col in bars.values()):
                raise ValueError('column length')
        for row in batch:
            row['strong'],row['half']=_flags(row,bars,okx,market)
    return rows
