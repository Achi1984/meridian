"""BTC/ETH confirmation at each closed 15m boundary, usable only at t+k."""
import math
from history import guard, M
from features135 import _bars, _index, END

DELAYS = (15, 30, 60, 120)


def confirmed(t, k, closes):
    idx = _index(t)-1
    if type(k) is not int or k not in DELAYS or t+k*M>END:
        raise ValueError('confirmation window')
    guard(t+k*M)
    j = idx+k//15
    signs = []
    for symbol in ('BTC','ETH'):
        a,b = closes[symbol][idx],closes[symbol][j]
        if not (0<a<math.inf and 0<b<math.inf):
            raise ValueError('invalid close')
        signs.append(bool(b>a))
    return all(signs)


def confirmations(root,longs):
    guard(END)
    closes = {s:_bars(root,s)['close'] for s in ('BTC','ETH')}
    result = {}
    for entry,*_ in longs:
        t = entry-5*M
        for k in DELAYS:
            if (t,k) in result:
                raise ValueError('duplicate signal')
            result[t,k] = confirmed(t,k,closes)
    return result
