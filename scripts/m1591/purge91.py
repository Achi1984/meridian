"""Which archived cases are not crypto, and what changes without them?

Usage: python purge91.py DAYS RAW1580. Also rebuilds classes.csv.
"""
import csv, re, sys
sys.path.insert(0, '../m1590')
from common90 import *
days, core, hold = setup(sys.argv[1], sys.argv[2])
src = open('../m13/registry/day7.py').read()
base = set(' '.join(re.findall(r"'([^']*)'", src[src.index('EXCLUDED = set('):src.index('.split()', src.index('EXCLUDED = set('))])).split())
tradfi = set(open('../m13/registry/noncrypto.txt').read().split()) | set(open('tradfi.txt').read().split())
born = {c: min(p) for c, p in days.items()}
# Stock contracts exist on Binance since January 2026. Older coins may share a ticker (ANT, MDT).
is_other = lambda c: c[:-4] in base or c[:-4] in tradfi and born.get(c, '2026') >= '2026'
unverified = {'QNTX', 'PREDICT'}
label = lambda c: 'other' if is_other(c) else 'unverified' if c[:-4] in unverified else 'crypto'
with open('classes.csv', 'w') as f:
    w = csv.writer(f, lineterminator='\n'); w.writerow(['coin', 'first', 'class'])
    w.writerows([c, born[c], label(c)] for c in sorted(days))
bad = lambda e: label(e.coin) != 'crypto'
save([dict(sample='core' if e.extra['core'] else 'held_back', coin=e.coin, day=e.day, age=e.age, side=e.side, cls=label(e.coin)) for e in core + hold if bad(e)], 'removed')
nog = lambda f: lambda e, bp, s: f(Event(e.coin, e.day, e.age, e.side, 120, e.ohlc, e.fund, e.volume, e.depth, e.phase, extra=e.extra), bp, s)
rows = []
for scope, ev, wrap in (('core', core, lambda f: f), ('held_back', hold, nog), ('after_0910', [e for e in hold if e.day > '2026-09-10'], nog)):
    for rule, f in (('M15.70', plain), ('M15.71', thirds), ('M15.73', only_short)):
        for kind, part in (('before', ev), ('crypto_only', [e for e in ev if not bad(e)])):
            z, r = report(rule, wrap(f), part); x = z.net.to_numpy(); b = np.random.default_rng(1520).choice(x, (5000, len(x))).mean(1)
            rows.append(dict(scope=scope, sample=kind, mean=x.mean(), sd=x.std(ddof=1), mean_low=np.percentile(b, 2.5), mean_high=np.percentile(b, 97.5), **r))
r = pd.DataFrame(rows); save(r, 'crypto_only'); pd.set_option('display.width', 220)
print(pd.read_csv('removed.csv').to_string()); print(r[['scope', 'sample', 'rule', 'n', 'net', 'dd', 'y2026', 'stress', 'ex_pct', 'mean', 'sd', 'mean_low', 'mean_high']].round(2).to_string(index=False))
