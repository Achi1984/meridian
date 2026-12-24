"""Shared setup for plan M15.81-90."""
import math, sys
import numpy as np, pandas as pd
sys.path.insert(0, '../m1580')
from engine80 import *
from engine80 import _pack
from check1580.reference import vol, weight

def setup(folder, raw):
    days = daily(folder)
    ev = [e for e in load(raw, days) if e.kept]
    return days, [e for e in ev if e.extra['core']], [e for e in ev if not e.extra['core']]

def op(days, e, j):
    return days[e.coin].get(shift(e.day, j), (math.nan,))[0]

def volatility(days, e):
    n = min(14, e.age - 1) if e.age == 7 else 14
    return vol([op(days, e, -j) for j in range(n, 0, -1)])

def vol_weights(days, core, targets):
    """Prior signals always come from the core history, strictly earlier days."""
    v = {(e.coin, e.day): volatility(days, e) for e in core + targets}
    return {(e.coin, e.day): weight(v[e.coin, e.day], [v[p.coin, p.day] for p in core if p.day < e.day], 'vol') for e in targets}

plain = lambda e, bp, s: simulate(e, bp, s, e.guard)
only_short = lambda e, bp, s: (thirds if e.side == -1 else plain)(e, bp, s)

def save(x, n):
    pd.DataFrame(x).to_csv(n + '.csv', index=False, float_format='%.6f')
