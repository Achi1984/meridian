"""M19.131/133 use only completed Binance USD-M perpetual bars.

Base-asset units: ALGO volume and taker_buy_volume, not quote volumes.
M19.134 forward() is isolated from the inputs used for entry decisions.
"""
import math
from pathlib import Path
import numpy as np

from history import guard
from regime120 import Q, START, END

PEERS = ('ADA','DOGE','ETH','SOL','XRP')
HORIZONS = (1,4,24)


def _bars(root, symbol):
    folder = 'm193' if symbol in ('BTC','ETH','ALGO') else 'm195transfer'
    with np.load(Path(root)/folder/f'{symbol}_perp.npz',allow_pickle=False) as data:
        t = data['time']
        guard(int(t.max())+Q)
        if not np.array_equal(t,np.arange(START,END,Q)):
            raise ValueError(f'{symbol} time grid')
        fields = ('close','volume','buy') if symbol=='ALGO' else ('close',)
        out = {k:data[k] for k in fields}
        if any(col.shape!=t.shape for col in out.values()):
            raise ValueError(f'{symbol} length')
        return out


def _index(t):
    if type(t) is not int or t%Q or not START+9*Q<=t<END:
        raise ValueError('signal coverage')
    guard(t)
    return (t-START)//Q


def _change(close,i,j):
    x,y = float(close[i]),float(close[j])
    if not (0<x<math.inf and 0<y<math.inf):
        raise ValueError('invalid close')
    return y/x-1


def _inputs(t, tables):
    i = _index(t)
    algo = tables['ALGO']
    def volume(start):
        v = algo['volume'][start:start+4]
        b = algo['buy'][start:start+4]
        if len(v)!=4 or len(b)!=4 or any(not 0<=x<=y<math.inf for x,y in zip(b,v)):
            raise ValueError('base volume')
        if not math.fsum(v)>0:
            raise ValueError('empty hour')
        return math.fsum(v),math.fsum(b)
    def moves(end):
        return [_change(tables[s]['close'],end-5,end-1) for s in PEERS]
    return (*volume(i-8), *volume(i-4), _change(algo['close'],i-5,i-1),
            moves(i-4), moves(i))


def inputs(times,root=Path('/tmp')):
    guard(END)
    tables = {s:_bars(root,s) for s in ('ALGO',*PEERS)}
    return {t:_inputs(t,tables) for t in times}


def _outcome(t,tables):
    idx = _index(t)-1
    def both(h):
        target = t+4*h*Q
        if target>END:
            return None
        guard(target)
        end = idx+4*h
        diffs = []
        for symbol in ('BTC','ETH'):
            close = tables[symbol]['close']
            if end>=len(close) or any(not 0<close[k]<math.inf for k in (idx,end)):
                return None
            diffs.append(_change(close,idx,end))
        return min(diffs)>0
    return tuple(both(h) for h in HORIZONS)


def forward(times,root=Path('/tmp')):
    """Ex-post diagnostic only. Both closing prices strictly above their t closes."""
    guard(END)
    tables = {s:_bars(root,s) for s in ('BTC','ETH')}
    return {t:_outcome(t,tables) for t in times}
