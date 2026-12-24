"""M15.76-80, plan #2510. Usage: python run80.py DAYS_FOLDER RAW1580.jsonl.gz"""
import math, sys
from collections import defaultdict
import numpy as np, pandas as pd
from engine80 import *
from engine80 import _pack
from check1580.reference import vol, weight, extend_long

days = daily(sys.argv[1])
events = load(sys.argv[2], days)
core = [e for e in events if e.kept and e.extra['core']]
hold = [e for e in events if e.kept and not e.extra['core']]
save = lambda x, n: pd.DataFrame(x).to_csv(n + '.csv', index=False, float_format='%.6f')
plain = lambda e, bp, s: simulate(e, bp, s, e.guard)
only_short = lambda e, bp, s: (thirds if e.side == -1 else plain)(e, bp, s)

# ---- M15.76
skipped = {}
def extender(limit, channel):
    def extend(e, net, bp, slip, credit, marks):
        if net <= 0:
            return None
        need = e.ohlc[120:limit + 1]
        key = (e.coin, e.day, limit)
        opens = [days[e.coin].get(shift(e.day, d), (math.nan,))[0] for d in range(-5, limit // 24 + 1)]
        skipped[key] = False
        entry, fee, m, c = e.ohlc[0, 0], bp / 1e4, list(marks), credit
        for h in range(120, limit + 1):
            # Data are checked in time order; only a gap met before the exit counts.
            if h >= len(e.ohlc) or not np.isfinite(e.ohlc[h]).all() or not np.isfinite(e.fund[h]) \
                    or not np.isfinite(opens[h // 24 + 5]):
                skipped[key] = True
                return None
            if h > 120:
                c -= e.fund[h]
            op, _, lo, _ = e.ohlc[h]
            mark = op / entry - 1 + c - fee
            d = h // 24 + 5
            why = None
            if h == limit:
                px, why = op, 'expiry'
            elif channel and h > 120 and h % 24 == 0 and op < min(opens[d - 10:d]):
                px, why = op, 'channel'
            elif lo <= entry:
                px, why = min(op, entry), 'breakeven'
            if why:
                ref = extend_long(entry, np.nan_to_num(need[:-1], nan=1e-9).tolist(), opens if channel else [1e-9] * 10 + opens[10:], limit)
                # Without the channel the reference still sees later opens, so compare only the channel rule.
                if channel and (ref[0], ref[2]) != (h, why):
                    raise ValueError((key, ref, h, why))
                if why == 'breakeven':
                    px *= 1 - slip / 1e4
                    m.append(mark)
                m.append(px / entry - 1 + c - fee - fee * px / entry)
                return _pack(m, h, px / entry, 1, c, fee, why)
            m.append(mark)
    return extend

long_a = lambda e, bp, s: simulate(e, bp, s, e.guard, extender(480, True) if e.side == 1 else None)
long_b = lambda e, bp, s: simulate(e, bp, s, e.guard, extender(240, False) if e.side == 1 else None)

# ---- M15.77 / 78, only strictly earlier signal days
def volatility(e):
    n = min(14, e.age - 1) if e.age == 7 else 14
    return vol([days[e.coin].get(shift(e.day, -j), (math.nan,))[0] for j in range(n, 0, -1)])

def weights(value, kind):
    out, prior = {}, []
    for day in sorted({e.day for e in core}):
        today = [(e, value(e)) for e in core if e.day == day]
        for e, v in today:
            out[e.coin, e.day] = weight(v, prior, kind)
        prior += [v for _, v in today]
    return out

wv, wd = weights(volatility, 'vol'), weights(lambda e: e.depth, 'depth')
books, rows = {}, []
for name, make, w in [('M15.70', plain, None), ('M15.71', thirds, None), ('M15.73', only_short, None),
                      ('M15.76A', long_a, None), ('M15.76B', long_b, None), ('M15.77', plain, wv), ('M15.78', plain, wd)]:
    z, r = report(name, make, core, w)
    books[name] = z
    base = books['M15.70']
    if name != 'M15.70':
        scale = base['size'].sum() / z['size'].sum() if w else 1.
        r.update(interval(weekly(z) * scale - weekly(base), 98 + 1/3 if name in ('M15.76A', 'M15.77', 'M15.78') else 95))
    r.update({'abs_' + k: v for k, v in interval(weekly(z)).items()})
    rows.append(r)
    z.round(8).to_csv('ledger_' + name[3:].replace('.', '') + '.csv', index=False)
summary = pd.DataFrame(rows); save(summary, 'summary')
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 50)
print(summary.drop(columns=['abs_level']).round(2).to_string(index=False))
save([dict(coin=k[0], day=k[1], limit=k[2], unavailable=v) for k, v in sorted(skipped.items())], 'extensions')
a, b = (books[k].query('side==1').set_index(['coin', 'day']) for k in ('M15.70', 'M15.76A'))
j = a[['net']].join(b[['net', 'hour', 'reason']], how='outer', lsuffix='_120').reset_index(); save(j, 'long_extension')
print(j[j.hour > 120].round(2).to_string(index=False), '\nunavailable', sum(skipped.values()), 'of', len(skipped))
print('weights', pd.Series(wv).describe().round(2).to_dict(), pd.Series(wd).describe().round(2).to_dict())

# ---- M15.79
index = {}
by_day = defaultdict(list)
for c, p in days.items():
    for d, v in p.items():
        by_day[d].append((c, v[0]))
def index_return(d0, d1):
    if (d0, d1) not in index:
        r = [days[c][d1][0] / o - 1 for c, o in by_day[d0] if d1 in days[c] and o > 0]
        index[d0, d1] = float(np.mean(r))
    return index[d0, d1]

parts, drops = [], []
for name in ('M15.70', 'M15.71', 'M15.73'):
    z = books[name].copy()
    z['market'] = [r.side * r.size_ * index_return(r.day, min(shift(r.day, math.ceil(r.hour / 24)), '2026-11-30'))
                   for r in z.rename(columns={'size': 'size_'}).itertuples()]
    z['excess'] = z.price - z.market
    z['net_excess'] = z.net - z.market
    z['year'] = z.day.str[:4]; z['quarter'] = pd.PeriodIndex(z.day, freq='Q').astype(str)
    for key in ('year', 'quarter', 'phase', 'age', 'side'):
        for k, g in z.groupby(key):
            parts.append(dict(rule=name, by=key, value=k, n=len(g), net=g.net.sum(), market=g.market.sum(), net_excess=g.net_excess.sum()))
    for key in ('year', 'phase'):
        for k in sorted(z[key].unique()):
            drops.append(dict(rule=name, without=k, net=z.net[z[key] != k].sum()))
    m = interval(weekly(z, 'net_excess'))
    c = z.groupby('coin').net.sum().sort_values(ascending=False)
    drops.append(dict(rule=name, without='best coin', net=z.net.sum() - c.iloc[0]))
    drops.append(dict(rule=name, without='best 10 coins', net=z.net.sum() - c.iloc[:10].sum()))
    print(name, 'net', round(z.net.sum(), 1), 'market part', round(z.market.sum(), 1), 'net excess', round(z.net_excess.sum(), 1), {k: round(v, 2) for k, v in m.items()}, 'weeks+', round((weekly(z)[weekly(z) != 0] > 0).mean(), 2))
save(parts, 'contributions'); save(drops, 'leave_out')
print(pd.DataFrame(parts).query("by!='quarter'").round(0).to_string(index=False)); print(pd.DataFrame(drops).round(0).to_string(index=False))

rng = np.random.default_rng(1579)
control = []
for age, side in [(7, -1), (30, -1), (30, 1)]:
    ev = [e for e in core if e.age == age and e.side == side]
    pools, own = [], []
    for e in ev:
        d5, d90 = shift(e.day, 5), shift(e.day, -90)
        pools.append(np.array([days[c][d5][0] / o - 1 for c, o in by_day[e.day] if c != e.coin and d5 in days[c] and d90 in days[c]]))
        own.append(e.extra['exit'] / e.ohlc[0, 0] - 1)
    keep = [i for i, p in enumerate(pools) if len(p) >= 10]
    actual = side * 250 * np.mean([own[i] for i in keep])
    sims = np.mean([side * 250 * pools[i][rng.integers(len(pools[i]), size=1000)] for i in keep], axis=0)
    control.append(dict(age=age, side=side, n=len(keep), actual=actual, random_mean=sims.mean(), random_p95=np.percentile(sims, 95), p=(1 + (sims >= actual).sum()) / 1001))
save(control, 'random_control'); print(pd.DataFrame(control).round(3).to_string(index=False))

# ---- M15.80, held-back events without squeeze guard
noguard = lambda e, bp, s: simulate(e, bp, s, 120)
def bare(f):
    def g(e, bp, s):
        old, e.guard = e.guard, 120
        try: return f(e, bp, s)
        finally: e.guard = old
    return g
rows = []
for scope, ev in [('core', core), ('held_back', hold), ('held_back_after_0910', [e for e in hold if e.day > '2026-09-10'])]:
    for name, f in [('M15.70', noguard), ('M15.71', bare(thirds)), ('M15.73', bare(only_short))]:
        z, r = report(name, f, ev)
        r.update(scope=scope, median=z.net.median(), mean=z.net.mean(), best=z.net.max())
        t = z.net.to_numpy(); b = np.random.default_rng(1520).choice(t, (5000, len(t))).mean(1)
        r.update(mean_low=np.percentile(b, 2.5), mean_high=np.percentile(b, 97.5)); rows.append(r)
        if scope == 'held_back': z.round(8).to_csv('held_back_' + name[3:].replace('.', '') + '.csv', index=False)
h = pd.DataFrame(rows); save(h, 'held_back')
print(h[['scope', 'rule', 'n', 'net', 'dd', 'win', 'double', 'harsh', 'ex_pct', 'long_net', 'short_net', 'mean', 'mean_low', 'mean_high', 'best']].round(2).to_string(index=False))
