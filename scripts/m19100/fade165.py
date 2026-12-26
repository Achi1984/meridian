"""M19.165. Closed OKX profile shape and Binance aggressive buyer share at first checkpoint."""
import json
import math
from pathlib import Path
import numpy as np
from history import guard, M
from profile160 import shape
from transfer120 import SYMBOLS, START, END, STEP


def _index(row):
    t,k = row['entry']-5*M,row['first']
    guard(t+5*M)
    if type(t) is not int or t%STEP or not START<=t<END:
        raise ValueError('invalid signal')
    if k is None:
        return None
    if type(k) is not int or k not in (60,120,180):
        raise ValueError('invalid checkpoint')
    cutoff = t+k*M
    guard(cutoff)
    if not START+16*STEP<=cutoff<=END:
        raise ValueError('insufficient coverage')
    return (cutoff-START)//STEP


def _share(volume,buy,j):
    v,b=volume[j-2:j],buy[j-2:j]
    if (len(v)!=2 or len(b)!=2 or any(not 0<=x<=y<math.inf for x,y in zip(b,v))
            or not math.fsum(v)>0):
        raise ValueError('invalid volume')
    return math.fsum(b)/math.fsum(v)


def _fill(row,bars,volume,buy):
    j=_index(row)
    if j is None:
        row.update(p=False,fade=False,prior_share=None,recent_share=None)
        return
    window=bars[j-16:j]
    if [b['time'] for b in window] != [START+i*STEP for i in range(j-16,j)]:
        raise ValueError('OKX window')
    prior,recent=_share(volume,buy,j-2),_share(volume,buy,j)
    row.update(p=shape(window)=='P',fade=recent<prior,prior_share=prior,recent_share=recent)


def enrich(root,audit):
    guard(END)
    grouped={}
    for row in audit:
        if row['coin'] not in ('ALGO',*SYMBOLS):
            raise ValueError('unknown symbol')
        if _index(row) is None:
            _fill(row,None,None,None)
        else:
            grouped.setdefault(row['coin'],[]).append(row)
    grid=np.arange(START,END,STEP)
    for symbol,batch in grouped.items():
        folder=Path(root)/('m193' if symbol in ('ALGO','ETH') else 'm195transfer')
        bars=json.loads((folder/f'{symbol}.json').read_bytes())['bars']
        with np.load(folder/f'{symbol}_perp.npz',allow_pickle=False) as data:
            v,b=data['volume'],data['buy']
            if (not np.array_equal(data['time'],grid) or v.shape!=grid.shape or b.shape!=grid.shape
                    or not np.array_equal([bar['time'] for bar in bars],grid)):
                raise ValueError('invalid grid')
        for row in batch:
            _fill(row,bars,v,b)
    return audit
