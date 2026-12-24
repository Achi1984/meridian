"""Fixed offline gates for study #2399. Volume windows end before entry."""
from math import isfinite
from numbers import Integral, Real
from statistics import median


def _valid(x):
    return isinstance(x, Real) and not isinstance(x, bool) and isfinite(x)


def _window(vol):
    if vol is None:
        return None
    data = tuple(vol)
    if len(data) != 60 or any(not _valid(x) or x < 0 for x in data):
        return None
    return median(data[:-5]), median(data[-5:])


def liquid(vol, amount):
    """M13.91. Check the original rounded notional, before any resizing."""
    window = _window(vol)
    if window is None or not _valid(amount) or amount <= 0:
        return False
    baseline, recent = window
    return bool(baseline > 0 and recent >= baseline / 2 and amount <= recent / 100)


def scaled(vol, target, rv):
    """M13.93. Cap by turnover first, then reduce by realized volatility."""
    window = _window(vol)
    if window is None or not _valid(target) or target <= 0 or not _valid(rv) or rv < 0:
        return 0.0
    factor = 1.0 if rv <= 0.02 else 0.02 / rv
    return float(min(target, window[1] / 100) * factor)


def funding_ok(funding):
    """M13.94. Negative values are a cost to the short."""
    return bool(_valid(funding) and funding > -0.005)


def choose(rows):
    """M13.92. Input tuples are (id, symbol, venue, start, end, volume).

    Only accepted positions occupy a symbol. Exit precedes entry at ties.
    End times never determine the priority of simultaneous entries.
    """
    seen = set()
    queue = []
    for key, symbol, venue, start, end, volume in rows:
        if key in seen or not symbol or venue not in ('Binance', 'OKX'):
            raise ValueError('invalid identifier or venue')
        if not all(isinstance(t, Integral) and not isinstance(t, bool) for t in (start, end)):
            raise ValueError('expected integer minutes')
        if end <= start or not _valid(volume) or volume < 0:
            raise ValueError('invalid time or turnover')
        seen.add(key)
        queue.append((start, -float(volume), venue != 'Binance', key, symbol, end))
    accepted = set()
    occupied = {}
    for start, _, _, key, symbol, end in sorted(queue):
        if symbol not in occupied or start >= occupied[symbol]:
            occupied[symbol] = end
            accepted.add(key)
    return accepted
