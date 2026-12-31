"""Reproduce the two independent coin-toss years in the supplied 'Trading Notes' slides.
NumPy 2.3.5. This reconstruction uses a common market and individual int8 directions.
No market data, trading fees, or prediction. Run with python luck.py.
"""
from math import comb, expm1, log1p, sqrt
import numpy as np

N, DAYS = 10_000, 252


def year(rng):
    market = rng.integers(0, 2, DAYS, dtype=np.int8)
    picks = rng.integers(0, 2, (N, DAYS), dtype=np.int8)
    wins = (market == picks).sum(axis=1)
    returns = 1.01**wins * 0.99**(DAYS-wins) - 1
    return np.where(market == picks, .01, -.01), wins, returns


def main():
    rng = np.random.Generator(np.random.PCG64(20261216))
    daily, wins, ret = year(rng)
    rank = np.argsort(-wins, kind='stable')
    a = rank[0]
    future, wins2, ret2 = year(rng)
    b = wins2.argmax()
    print('NumPy', np.__version__, 'winner indices (zero-based)', a, b)
    for i in [a, b]:
        print('ranks', 1+(wins>wins[i]).sum(), 1+(wins2>wins2[i]).sum(),
              'returns', ret[i], ret2[i])
    for data in [daily[a], future[a]]:
        path = np.r_[1., np.cumprod(1+data)]
        dd = path / np.maximum.accumulate(path) - 1
        end = dd.argmin()
        print('wins, Sharpe, drawdown, peak day, trough day',
              (data>0).sum(), sqrt(DAYS)*data.mean()/data.std(ddof=1),
              dd[end], path[:end+1].argmax(), end)
    print('first 21', ''.join('W' if x>0 else 'L' for x in daily[a,:21]))
    print('21-day returns', (1+daily[a].reshape(12,21)).prod(axis=1)-1)
    print('median year 1', np.median(ret))
    print('counts >= 0%, 30%, 44%, 59%, 76%', [(ret>=t).sum().item() for t in (0,.30,.44,.59,.76)])
    for size in [1,10,100,1000,N]:
        ids = rank[:size]
        print('top', size, 'means and year-two winners', ret[ids].mean(),
              ret2[ids].mean(), (ret2[ids]>0).sum())
    group = ret2[rank[:100]]
    print('top 100 next-year min, median, max', group.min(), np.median(group), group.max())
    print('final balances, hold A / start at selection / hindsight',
          1e4*(1+ret[a])*(1+ret2[a]), 1e4*(1+ret2[a]), 1e4*(1+ret[a])*(1+ret2[b]))
    p = sum(comb(DAYS,k) for k in range(158,DAYS+1))/2**DAYS
    print('single probability, inverse', p, 1/p)
    for n in [10_000,30_000,50_000]:
        print('at least one such outcome in',n,'independent trials',-expm1(n*log1p(-p)))
    assert (wins[a],wins2[a],wins2[b],wins[b]) == (158,119,160,121)
    assert round(ret[a]*100,2)==87.28 and round(ret2[a]*100,2)==-14.15
    assert (group>0).sum()==54 and round(group.mean()*100,2)==2.14


if __name__ == '__main__':
    main()
