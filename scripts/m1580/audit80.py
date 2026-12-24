"""M15.80 step 1: compare the independent engine with the archived ledgers.

Usage: python audit80.py DAYS_FOLDER RAW1580.jsonl.gz
"""
import sys
import numpy as np, pandas as pd
from engine80 import daily, load, simulate, thirds, report

days = daily(sys.argv[1])
events = load(sys.argv[2], days)
sig = pd.read_csv('../m1575/signals.csv')
core = [e for e in events if e.kept and e.extra['core']]
assert [(e.coin, e.day, e.age, e.side) for e in core] == list(sig[['coin', 'day', 'age', 'side']].itertuples(index=False, name=None))
plain = lambda e, bp, s: simulate(e, bp, s, e.guard)
rules = {'switch': plain, 'thirds': thirds, 'only_short': lambda e, bp, s: (thirds if e.side == -1 else plain)(e, bp, s)}
old = pd.read_csv('../m1575/summary.csv').query("scope=='all'").set_index('rule')
rows = []
for k, make in rules.items():
    z, row = report(k, make, core)
    ref = pd.read_csv(f'../m1575/all_{k}.csv')
    assert list(zip(z.coin, z.day, z.hour, z.reason)) == list(zip(ref.coin, ref.day, ref.hour, ref.reason)), k
    err = max(np.abs(z[c] - ref[c]).max() for c in ('price', 'credit', 'fees', 'net'))
    diff = {a: abs(row[b] - old.loc[k, a]) for a, b in [('net', 'net'), ('dd', 'dd'), ('double', 'double'), ('harsh', 'harsh'), ('ex2025', 'ex2025'), ('stress', 'stress'), ('ex_pct', 'ex_pct')]}
    rows.append(dict(rule=k, trades=len(z), max_trade_diff=err, max_summary_diff=max(diff.values())))
out = pd.DataFrame(rows)
print(out.to_string(index=False))
assert out.max_trade_diff.max() < 1e-6 and out.max_summary_diff.max() < 1e-6
out.to_csv('audit_engine.csv', index=False, float_format='%.10f')
