"""SA39–40. Reproduce the supplied coin-toss post in isolation from market data."""
from math import comb, expm1, log1p
import json
import numpy as np


def probability(n=252, threshold=158):
    return sum(comb(n, k) for k in range(threshold, n+1)) / 2**n


def year(rng):
    market = rng.integers(0, 2, size=252, dtype=np.int8)
    calls = rng.integers(0, 2, size=(10000, 252), dtype=np.int8)
    return calls == market


def measure(wins):
    daily = np.where(wins, .01, -.01)
    nav = np.r_[1., np.cumprod(1+daily)]
    dd = nav/np.maximum.accumulate(nav) - 1
    trough = int(dd.argmin())
    peak = int(nav[:trough+1].argmax())
    return dict(wins=int(wins.sum()), return_pct=100*(nav[-1]-1),
                sharpe=float(daily.mean()/daily.std(ddof=1)*np.sqrt(252)),
                drawdown_pct=100*dd[trough], peak_day=peak, trough_day=trough,
                wins_per_21_days=wins.reshape(12,21).sum(axis=1).tolist())


def compounded(count):
    return 1.01**count*.99**(252-count)-1


def run():
    rng = np.random.Generator(np.random.PCG64(20261216))
    first = year(rng)
    n = first.sum(axis=1)
    # Exact win counts avoid accidental floating point tiebreaks.
    order = np.argsort(-n, kind='stable')
    a = order[0]
    second = year(rng)
    m = second.sum(axis=1)
    b = m.argmax()
    r,s = compounded(n),compounded(m)
    groups = {}
    for size in (1,10,100,1000,10000):
        ids = order[:size]
        z = s[ids]
        groups[str(size)] = dict(first_mean_pct=100*r[ids].mean(),
                                  second_mean_pct=100*z.mean(), second_up=int((z>0).sum()),
                                  second_min_pct=100*z.min(), second_median_pct=100*np.median(z),
                                  second_max_pct=100*z.max())
    p = probability()
    return dict(seed=20261216, numpy=np.__version__, first_winner_id=int(a+1),
                first=measure(first[a]), second=measure(second[a]),
                first_winner_second_rank=int((m>m[a]).sum()+1),
                second_winner_id=int(b+1), second_winner_first_rank=int((n>n[b]).sum()+1),
                second_winner_first_pct=100*r[b],second_winner_second_pct=100*s[b],
                first_counts={str(k):int((r>=k/100).sum()) for k in (0,30,44,59,76)},
                first_median_pct=100*np.median(r), groups=groups,
                post_pick_usd=10000*(1+s[a]), full_history_usd=10000*(1+r[a])*(1+s[a]),
                hindsight_usd=10000*(1+r[a])*(1+s[b]),
                family_prob_pct={str(k):-100*expm1(k*log1p(-p)) for k in (1,10000,30000,50000)},
                one_in=1/p)


if __name__ == '__main__':
    print(json.dumps(run(), allow_nan=False, indent=2))
