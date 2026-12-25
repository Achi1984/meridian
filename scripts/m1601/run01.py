"""M16.01, plan #2522. Usage: python run01.py XAU1H.csv.gz"""
import sys
import numpy as np, pandas as pd
from aurum import *

A, B, C = pd.Timestamp('2010-01-01'), pd.Timestamp('2025-10-18'), pd.Timestamp('2026-12-01')
SPREAD = 2.3e-4                                   # full spread of the demo account
x = pd.read_csv(sys.argv[1], index_col=0, parse_dates=True)
assert x.index.max() < C
p = pd.DataFrame({f'{k}_{s}': x[k] * (1 + (SPREAD if s == 'ask' else 0)) for k in 'ohlc' for s in ('bid', 'ask')})
pd.set_option('display.width', 220); rows = []
def add(name, z, main=False):
    if len(z) < 2: return
    r = dict(case=name, **stats(z)); lo, hi = bound(z) if len(z) >= 30 else (np.nan, np.nan)
    rows.append(dict(r, low_r=lo / STOP, high_r=hi / STOP, gross_pct=40 * z.gross.sum(), financing_pct=40 * z.financing.sum()))
main = simulate(p, start=A, end=B); add('Prüfzeitraum HAUPT', main)
stress = simulate(p, start=A, end=B, spread=2, slip=1e-4); add('Prüfzeitraum Stress', stress)
quick = simulate(p, hourly=False, start=A, end=B); add('Prüfzeitraum Nebenfall sofort', quick)
main.to_csv('trades.csv', index=False, float_format='%.7f')
for a, b in ((2010, 2015), (2015, 2020), (2020, 2026)): add(f'{a}–{b - 1}', main[(main.entry_time.dt.year >= a) & (main.entry_time.dt.year < b)])
for s, n in ((1, 'Long'), (-1, 'Short')): add(n, main[main.side == s])
day = x.c.groupby(x.index.normalize()).last(); day = day[day.index.dayofweek < 5]
vola = (np.log(day).diff().rolling(20).std() * np.sqrt(252)).shift(1)       # known before the entry day
v = vola.reindex(main.entry_time.dt.normalize(), method='ffill').to_numpy()
add('Schwankung ab 20 %', main[v >= .2]); add('Schwankung unter 20 %', main[v < .2])
for y, g in main.groupby(main.entry_time.dt.year): add(str(y), g)
for n, h in (('HAUPT', True), ('sofort', False)): add(f'Entwicklungszeitraum ab 18.10.2025 {n}', simulate(p, hourly=h, start=B, end=C))
t = pd.DataFrame(rows); t.to_csv('results.csv', index=False, float_format='%.4f'); print(t.round(3).to_string(index=False))
m, s = t.iloc[0], t.iloc[1]
print('BELEGT' if m.low_r > 0 and m.pf >= 1.1 and s.account_pct > 0 else 'WIDERLEGT als dauerhafter Vorteil' if m.mean_r <= 0 else 'OFFEN')
print('Volatilität 20 Tage zuletzt', round(vola.iloc[-1], 3), 'Anteil Tage >=20% 2010-2025', round((vola[A:B] >= .2).mean(), 3), 'ab 10/2025', round((vola[B:] >= .2).mean(), 3))
