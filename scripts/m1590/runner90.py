"""M15.85-87, plan #2513. Usage: python runner90.py DAYS RAW_PREFIX"""
from common90 import *
from collections import Counter
from check1590.reference import runner_signal, auc
from fetch86 import candidates, signals

days = daily(sys.argv[1])
x = candidates(days)
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 60)
rng = np.random.default_rng(1590)
for i in rng.choice(len(x), 3000, replace=False):          # spot check against the reference
    r = x.iloc[i]; p = days[r.coin]
    o = [p[shift(r.day, -j)][0] for j in range(20, -1, -1)]; v = [p[shift(r.day, -j)][2] for j in range(21, 0, -1)]
    assert runner_signal(o, v) == bool(r.breakout and r.ratio >= 3), (r.coin, r.day)

# ---- M15.85
y = x[x.ahead.notna()].copy(); y['runner'] = y.ahead >= .5; y['year'] = y.day.str[:4]
rules = {'breakout': y.breakout, 'volume3x': y.ratio >= 3, 'R': y.breakout & (y.ratio >= 3)}
rows = []
for yr in ['all'] + sorted(y.year.unique()):
    m = slice(None) if yr == 'all' else (y.year == yr)
    b = y.runner[m]
    for k, s in rules.items():
        s = s[m]; rows.append(dict(year=yr, rule=k, days=len(b), base_rate=100 * b.mean(), signals=s.sum(), precision=100 * b[s].mean(),
                                   recall=100 * s[b].mean(), lift=b[s].mean() / b.mean(), median_ahead=100 * y.ahead[m][s].median()))
save(rows, 'runner_detection'); print(pd.DataFrame(rows).query("year=='all' or rule=='R'").round(2).to_string(index=False))

# ---- M15.86
s = signals(x).groupby('day', sort=False).head(8)
raw = {}
for i in (0, 1):
    with gzip.open(f'{sys.argv[2]}{i}.jsonl.gz', 'rt') as f:
        for coin, day, bars, rates in map(json.loads, f):
            raw[coin, day] = bars, rates
assert set(raw) == set(zip(s.coin, s.day))
status = Counter()
def path(coin, day):
    bars, rates = raw[coin, day]
    a = np.array([b[:4] if b else [np.nan] * 4 for b in bars]); f = np.zeros(len(a))
    apply_funding(f, rates, a[0, 0], a[:, 0], checked=0)
    f[0] = 0
    return a, f
def ride(e, bp, slip):
    """Hourly 10 % net cap, daily channel exit, at most 480 hours.

    When data end first, the slot stays occupied up to the gap and the position is
    closed at the last known open, flagged as data_end."""
    a, f = e.ohlc, e.fund; entry, fee, c, m = a[0, 0], bp / 1e4, 0., []
    opens = [op(days, e, d) for d in range(-10, 21)]
    for h in range(481):
        if h >= len(a) or not np.isfinite(a[h]).all() or not np.isfinite(f[h]):
            if h == 0: return None
            px = a[h - 1, 0]; m[-1] -= fee * px / entry
            status['data_end'] += bp == 7
            return _pack(m, h - 1, px / entry, 1, c, fee, 'data_end')
        c -= f[h]; o, _, lo, _ = a[h]
        cap = entry * max(.9, (.9 + fee - c) / (1 - fee)); why = None
        if lo <= cap: px, why = min(o, cap) * (1 - slip / 1e4), 'stop'
        d = h // 24
        if h and h % 24 == 0 and o > cap and (h == 480 or o < min(opens[d:d + 10])): px, why = o, 'expiry' if h == 480 else 'channel'
        mark = o / entry - 1 + c - fee
        if why:
            if why == 'stop': m.append(mark)
            m.append(px / entry - 1 + c - fee - fee * px / entry)
            return _pack(m, h, px / entry, 1, c, fee, why)
        m.append(mark)
from engine80 import _pack, apply_funding
ev = []
for r in s.itertuples():
    a, f = path(r.coin, r.day)
    if not np.isfinite(a[0]).all() or abs(a[0, 0] / r.o - 1) > 1e-9: status['entry_mismatch'] += 1; continue
    e = Event(r.coin, r.day, int(r.age), 1, 480, a, f, float(r.ratio), extra=dict(exit=np.nan, core=False))
    ev.append(e)
print('candidates', len(s), 'usable', len(ev), dict(status))
z86, r86 = report('M15.86', ride, ev); r86.update(interval(weekly(z86), 99.))
z86.to_csv('ledger_86.csv', index=False, float_format='%.8f')
print(z86.reason.value_counts().to_dict(), z86.groupby(z86.day.str[:4]).net.agg(['size', 'sum']).round(0).to_dict())
gap = z86[z86.reason == 'data_end']; print('data_end trades', len(gap), gap.net.sum())
save(gap, 'runner_data_end')
young = z86.age <= 90; print('age<=90', young.sum(), z86.net[young].sum(), 'older', z86.net[~young].sum())
rows = [r86]

# ---- M15.87
a77 = pd.read_csv('../m1580/ledger_77.csv'); w1, w2 = weekly(a77), weekly(z86); both = (w1 + w2) / 2
eq = CASH + both.cumsum(); dd = 100 * (1 - eq / np.maximum.accumulate(np.r_[CASH, eq])[1:]).max()
sep = lambda w: 100 * (1 - (CASH + w.cumsum()) / np.maximum.accumulate(np.r_[CASH, CASH + w.cumsum()])[1:]).max()
c = dict(corr=np.corrcoef(w1, w2)[0, 1], net77=w1.sum(), net86=w2.sum(), combined=both.sum(), weekly_dd77=sep(w1), weekly_dd86=sep(w2), weekly_dd_combined=dd, **interval(both))
save([c], 'complement'); save(rows, 'summary_runner')
print(pd.DataFrame(rows).round(2).to_string(index=False)); print({k: round(float(v), 3) for k, v in c.items()})
