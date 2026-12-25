"""M16.02 evaluation sheet for Aurum. Read only.

Usage: python sheet02.py TRADES.csv [CANDLES.csv]
TRADES.csv holds the closed demo parts: opened, closed, side, qty, entry, exit, booked, total.
`total` is the size opened. A position counts as a trade only when all of it is closed.
"""
import sys
import numpy as np, pandas as pd
from aurum import STOP, RATE, nights, signals, simulate

DECIDE, LIMIT_USD, LIMIT_R = 30, -3000, -5
t = pd.read_csv(sys.argv[1], parse_dates=['opened', 'closed'])
rows = []
for (o, s, e), g in t.groupby(['opened', 'side', 'entry']):           # parts of one position are one trade
    q = g.total.iloc[0]; size = q * e; done = abs(g.qty.sum() - q) < 1e-6
    assert g.qty.sum() <= q + 1e-6 and g.total.nunique() == 1
    ret = sum(s * r.qty * (r.exit / e - 1) for r in g.itertuples()) / q
    fin = sum(r.qty / q * nights(o, r.closed) for r in g.itertuples()) * (-(RATE[2026] + 2.5) if s == 1 else RATE[2026] - 2.5) / 36000
    rows.append(dict(status='closed' if done else 'open rest', opened=o, closed=g.closed.max(), side=s, notional=size, planned_risk_usd=size * STOP, booked=g.booked.sum(),
                     r=ret / STOP, r_after_financing=(ret + fin) / STOP, financing_usd=fin * size, at_40000=40000 * (ret + fin)))
z = pd.DataFrame(rows); z.to_csv('demo_trades_r.csv', index=False, float_format='%.4f')
print('Positionen mit offenem Rest, nicht als Trade gezählt:', (z.status != 'closed').sum())
part, z = z, z[z.status == 'closed']
g, l = z.r_after_financing.clip(lower=0).sum(), -z.r_after_financing.clip(upper=0).sum()
print(z.to_string(index=False, float_format="%.2f"))
print(f'Trades {len(z)} | Summe {z.booked.sum():.2f} USD | {z.r_after_financing.sum():.2f} R | Profitfaktor {g / l if l else float("nan"):.2f}')
print('Abbruch USD', part.booked.sum() <= LIMIT_USD, '| Vergleichswert R', z.r_after_financing.sum() <= LIMIT_R, '| Profitfaktor zählt ab', DECIDE, 'Trades, es fehlen', max(0, DECIDE - len(z)))
if len(sys.argv) > 2:
    c = pd.read_csv(sys.argv[2], index_col=0, parse_dates=True); half = 2.3e-4 / 2
    p = pd.DataFrame({f'{k}_{b}': c[k] * (1 + (half if b == 'ask' else -half)) for k in 'ohlc' for b in ('bid', 'ask')})
    m = simulate(p, start=pd.Timestamp('2026-12-14 01:00')); m['r'] = m.net / STOP
    m['traded'] = [bool(((part.side == x.side) & ((part.opened - x.entry_time).abs() <= pd.Timedelta(hours=1))).any()) for x in m.itertuples()]
    m.to_csv('demo_rule_check.csv', index=False, float_format='%.5f'); print(m[['entry_time', 'exit_time', 'side', 'entry', 'r', 'reason', 'traded']].to_string(index=False, float_format="%.3f"))
