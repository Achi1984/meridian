"""M15.92 step 2 and M15.93. Usage: python run92.py DAYS RAW1580 (needs stops.csv)"""
import sys
sys.path.insert(0, '../m1590')
from common90 import *
from stops92 import DELAYS, stop_level

days, core, _ = setup(sys.argv[1], sys.argv[2])
x = pd.read_csv('stops.csv', float_precision='round_trip')
for d in DELAYS:
    # positive = worse than the stop price for the position being closed
    x[f'bp_{d}'] = -x.side * (x[f'fill_{d}'] / x.level - 1) * 1e4
x['modelled_bp'] = [max(0, -s * (o / l - 1) * 1e4) for s, o, l in zip(x.side, x.open, x.level)]
x['year'] = x.day.str[:4]
rows = []
def stat(name, y):
    for d in DELAYS:
        v = y[f'bp_{d}'].dropna()
        rows.append(dict(group=name, delay=d, n=len(v), missing=len(y) - len(v), median=v.median(), mean=v.mean(), p95=v.quantile(.95), worst=v.max(), better=100 * (v < 0).mean(), modelled=y.modelled_bp.mean()))
stat('all', x); [stat('short' if s < 0 else 'long', y) for s, y in x.groupby('side')]; [stat(k, y) for k, y in x.groupby('year')]
s = pd.DataFrame(rows); save(s, 'slippage'); pd.set_option('display.width', 220); print(s.round(1).to_string(index=False))
print(x.sort_values('bp_2', ascending=False)[['coin', 'day', 'hour', 'bp_0.5', 'bp_2', 'bp_10', 'bp_60', 'modelled_bp']].head(10).round(0).to_string(index=False))

M = x.set_index(['coin', 'day'])
def measured(e, bp, slip, plan, delay):
    """Same simulation, but a stop is filled at the measured price."""
    r = simulate(e, bp, 0, plan)
    if r['reason'] != 'stop': return r
    m = M.loc[(e.coin, e.day)] if (e.coin, e.day) in M.index else None
    px = m[f'fill_{delay}'] if m is not None and m.hour == r['hour'] else np.nan
    if not np.isfinite(px):
        return simulate(e, bp, 200, plan)
    s, fee, q = e.side, bp / 1e4, px / e.ohlc[0, 0]
    marks = r['marks'].copy(); marks[-1] = s * (q - 1) + r['credit'] - fee - fee * q
    return _pack(marks, r['hour'], q, s, r['credit'], fee, 'stop')
def measured_thirds(e, bp, slip, delay):
    whole = measured(e, bp, slip, e.guard, delay); legs = [whole]; p0 = e.ohlc[0, 0]
    for lv in (.1, .2):
        k = next((h + 1 for h in range(119) if e.side * e.ohlc[h, 0] >= e.side * p0 * (1 + e.side * lv) - 1e-12 * p0), 120)
        legs.append(measured(e, bp, slip, k, delay) if k < e.guard else whole)
    n = max(len(l['marks']) for l in legs)
    out = {k: sum(l[k] for l in legs) / 3 for k in ('price', 'credit', 'fees', 'net')}
    return dict(out, marks=np.mean([np.pad(l['marks'], (0, n - len(l['marks'])), mode='edge') for l in legs], 0), hour=whole['hour'], reason=whole['reason'], parts=0)
from engine80 import _pack
out = []
for rule, base, f in (('M15.70', plain, lambda d: lambda e, bp, s: measured(e, bp, s, e.guard, d)), ('M15.71', thirds, lambda d: lambda e, bp, s: measured_thirds(e, bp, s, d))):
    for name, g in [('modelled', base)] + [(f'measured_{d}s', f(d)) for d in DELAYS]:
        items = [(e, g(e, 7, 0), 1.) for e in core]; z, dd = account(items, 7); gg = z.net[z.net > 0].sort_values(ascending=False)
        out.append(dict(rule=rule, case=name, n=len(z), net=z.net.sum(), dd=dd, ex_pct=z.net.sum() - gg.iloc[:-(-len(z) // 20)].sum(), y2026=z.net[z.day >= '2026'].sum()))
save(out, 'accounts'); print(pd.DataFrame(out).round(1).to_string(index=False))
