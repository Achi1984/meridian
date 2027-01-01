"""WT161–165. UTC 15-minute month slices with direct liquidation observations."""
from functools import lru_cache
from threading import Lock

import history
from extra import DAY, BAR, SHIFT, index, stamp, collect, f, _klines

_locks = [Lock() for _ in range(12)]


@lru_cache(maxsize=180)
def _btc(day):
    rows, _, issue = _klines('BTC', day)
    if issue:
        raise RuntimeError(issue)
    return tuple(rows[index(day)+i] for i in range(96))


def load(task):
    """Index 96 opens the month. Missing source files raise, never imply zero events."""
    symbol, y, m = task
    ym = y, m
    if (symbol not in ('SOL','ETH','XRP','DOT','WLD') or not 1 <= m <= 12
            or not (2022,1) <= ym <= (2026,11) or symbol == 'WLD' and ym < (2023,8)):
        raise ValueError(task)
    nxt = (y+1,1) if m == 12 else (y,m+1)
    start, end = stamp(*ym), stamp(*nxt)
    offset = index(start-DAY)
    _, sample, url, digest, failure = collect._sample((symbol,start))
    if not digest:
        raise RuntimeError((url, failure))
    events = {i+SHIFT-offset: v for i,v in sample.items()}
    oi = {}
    for day in (start, start+DAY):
        _, observations, _, issue = f._daily((symbol,day))
        if issue:
            raise RuntimeError(issue)
        oi.update({i+SHIFT-offset: v for i,v in observations.items()})
    _, bars, grid, funding, _ = history._month((symbol,ym,nxt))
    if len(bars) != (end-start)//BAR:
        raise ValueError('incomplete monthly bars')
    gaps = {index(t)-offset for t in f.gaps(grid,start,end)}
    rates = {i-offset: r for i,r in funding.items()}
    with _locks[m-1]:
        btc = [bar for t in (start-DAY, start, start+DAY) for bar in _btc(t)]
    return dict(bars=[None]*96+bars,btc=btc,rates=rates,gaps=gaps,oi=oi,events=events)
