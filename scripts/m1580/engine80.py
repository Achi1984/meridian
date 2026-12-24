"""Independent offline engine for plan #2510. Imports no earlier Meridian code.

A position is simulated hour by hour from raw OHLC and funding. The account
replays positions in signal order with shared slots.
"""
import csv, glob, gzip, json, math
from dataclasses import dataclass, field
import numpy as np
import pandas as pd

T0 = pd.Timestamp('2021-12-01')
T1 = pd.Timestamp('2026-12-01')
BASE, CASH, SLOTS = 250.0, 5000.0, 4
COSTS = {'normal': (7, 0), 'double': (14, 0), 'harsh': (14, 50)}


@dataclass
class Event:
    coin: str
    day: str
    age: int
    side: int
    guard: int
    ohlc: np.ndarray            # hourly, up to 480 bars, NaN when missing
    fund: np.ndarray            # rate * mark / entry at hour h, NaN when unusable
    volume: float
    depth: float = float('nan')
    phase: str = ''
    kept: bool = True
    extra: dict = field(default_factory=dict)

    @property
    def start(self):
        return (pd.Timestamp(self.day) - T0).days * 24


def daily(folder):
    """(coin -> day -> (open, close, quote volume)) from the archived daily files."""
    out = {}
    for i in range(8):
        with open(f'{folder}/days{i}.csv') as f:
            for c, d, o, cl, v in csv.reader(f):
                if d == 'missing':
                    continue
                if d >= '2026-12-01':
                    raise ValueError(d)
                out.setdefault(c, {})[d] = (float(o), float(cl) if cl else math.nan, float(v) if v else math.nan)
    return out


def shift(day, n):
    return str((pd.Timestamp(day) + pd.Timedelta(days=n)).date())


def apply_funding(fund, rates, entry, opens, checked=120):
    """Fill settlements in place. NaN marks an unusable or skipped settlement.

    A missing archived mark price is replaced by the contract's hourly open.
    When the cadence changes, a gap up to the longer interval is regular.
    Hours up to `checked` were already validated by the archived panels.
    """
    prev = old = None
    for h, n, rate, mark in rates:
        if h > 0:
            fund[h] += rate * (mark if mark else opens[h]) / entry
        if prev is not None and h > checked and h - prev > max(old, n):
            fund[min(prev + old, h)] = np.nan
        prev, old = h, n
    if prev is None or len(fund) - 1 - prev > 8:
        fund[max(checked, prev or 0) + 1:] = np.nan


def load(raw, days, panels='../m1485', signals='../m1575/signals.csv', eligible='../m1560/eligibility.csv'):
    """All archived D7/D30 events. `extra['core']` marks the 507 contracts."""
    x = pd.concat([pd.read_csv(p, float_precision='round_trip') for p in sorted(glob.glob(panels + '/panel????.csv'))])
    x = x[x.age.isin([7, 30]) & (x.status == 'ok')].set_index(['coin', 'day'])
    guard = pd.read_csv(signals).set_index(['coin', 'day']).guard.to_dict()
    core = set(pd.read_csv(eligible).coin)
    events = []
    with gzip.open(raw, 'rt') as f:
        for coin, day, bars, rates in map(json.loads, f):
            r = x.loc[coin, day]
            age = int(r.age)
            p = days[coin]
            hist = [p.get(shift(day, -j)) for j in range(1, 23)]
            if age == 7:
                v = [hist[j - 1][2] if hist[j - 1] else math.nan for j in range(2, 7)]
                kept = all(np.isfinite(v)) and min(v) > 0 and v[0] >= np.median(v[1:])
                side = -1
            else:
                kept, opens = True, [h[0] for h in hist[:21]]
                side = 1 if opens[0] > max(opens[1:]) else -1
            a = np.array([b[:4] if b else [np.nan] * 4 for b in bars])
            q = np.array([b[4] if b else np.nan for b in bars])
            fund = np.zeros(len(a))
            apply_funding(fund, rates, r.entry, a[:, 0])
            events.append(Event(coin, day, age, side, guard.get((coin, day), 120), a, fund, float(r.volume),
                                float(r.depth), r.phase, bool(kept),
                                dict(core=coin in core, exit=float(r.exit), quote=q,
                                     oi=float(r.oi), funding=float(r.funding))))
    events.sort(key=lambda e: (e.day, -e.volume, e.coin))
    return events


def simulate(e, bp, slip, exit_hour=120, extend=None, stop=.10):
    """Marks in units of notional, plus price, credit, fees and exit reason.

    extend(h, state) may return None to keep holding past hour 120.
    """
    s, fee = e.side, bp / 1e4
    entry = e.ohlc[0, 0]
    credit, marks = 0.0, []
    for h in range(len(e.ohlc)):
        credit -= s * e.fund[h]
        op, hi, lo, _ = e.ohlc[h]
        x = op / entry
        value = s * (x - 1) + credit - fee
        # price at which the net loss after exit fee reaches the cap
        cap = (1 - stop + fee - credit) / (1 - fee) if s == 1 else (1 + stop - fee + credit) / (1 + fee)
        cap = max(1 - stop, cap) if s == 1 else min(1 + stop, max(cap, 0))
        gap = x <= cap if s == 1 else x >= cap
        planned = h == exit_hour
        if h < 120 and not (planned and not gap):
            touched = lo <= entry * cap if s == 1 else hi >= entry * cap
            if touched:
                px = (min(op, entry * cap) if s == 1 else max(op, entry * cap)) * (1 - s * slip / 1e4)
                marks += [value, s * (px / entry - 1) + credit - fee - fee * px / entry]
                return _pack(marks, h, px / entry, s, credit, fee, 'stop')
        if planned:
            if h == 120 and extend is not None:
                net = value - fee * x
                res = extend(e, net, bp, slip, credit, marks)
                if res is not None:
                    return res
            px = e.extra['exit'] if h == 120 else op
            marks.append(s * (px / entry - 1) + credit - fee - fee * px / entry)
            return _pack(marks, h, px / entry, s, credit, fee, 'expiry' if h == 120 else 'warning')
        marks.append(value)
    raise ValueError((e.coin, e.day, 'path too short'))


def _pack(marks, hour, x, s, credit, fee, reason):
    price, fees = s * (x - 1), fee * (1 + x)
    return dict(marks=np.array(marks), hour=hour, price=price, credit=credit, fees=fees,
                net=price + credit - fees, reason=reason, parts=0)


def thirds(e, bp, slip):
    """One third each at +10 % and +20 % (hourly open), filled at the next open."""
    whole = simulate(e, bp, slip, e.guard)
    legs = [whole]
    entry = e.ohlc[0, 0]
    for level in (.1, .2):
        fill = next((h + 1 for h in range(119)
                     if e.side * e.ohlc[h, 0] >= e.side * entry * (1 + e.side * level) - 1e-12 * entry), 120)
        legs.append(simulate(e, bp, slip, fill) if fill < e.guard else whole)
    n = max(len(l['marks']) for l in legs)
    out = {k: sum(l[k] for l in legs) / 3 for k in ('price', 'credit', 'fees', 'net')}
    out.update(marks=np.mean([np.pad(l['marks'], (0, n - len(l['marks'])), mode='edge') for l in legs], axis=0),
               hour=whole['hour'], reason=whole['reason'], parts=sum(l['reason'] == 'warning' and l is not whole for l in legs[1:]))
    return out


def account(items, bp, omit=None, slots=SLOTS, base=BASE):
    """items: (event, result, weight). Results are in units of notional."""
    curve = np.zeros((T1 - T0).days * 24 + 1)
    open_, rows = {}, []
    for e, r, w in items:
        if omit is not None and omit(e):
            continue
        t = e.start
        open_ = {c: v for c, v in open_.items() if v[0] > t}
        size = base * w
        used = sum(v[1] for v in open_.values())
        if e.coin in open_ or len(open_) >= slots or CASH + curve[:t + 1].sum() < used + size * (1 + bp / 1e4):
            continue
        m = r['marks'] * size
        open_[e.coin] = (t + len(m) - 1, size)
        curve[t:t + len(m)] += np.diff(m, prepend=0.)
        rows.append(dict(coin=e.coin, day=e.day, age=e.age, side=e.side, phase=e.phase, slots=len(open_), size=size,
                         hour=r['hour'], price=r['price'] * size, credit=r['credit'] * size,
                         fees=r['fees'] * size, net=r['net'] * size, reason=r['reason'], parts=r['parts']))
    z = pd.DataFrame(rows, columns=['coin', 'day', 'age', 'side', 'phase', 'slots', 'size', 'hour', 'price', 'credit', 'fees', 'net', 'reason', 'parts'])
    eq = np.r_[CASH, CASH + curve.cumsum()]
    if abs(eq[-1] - CASH - z.net.sum()) > 1e-6:
        raise ValueError('ledger and equity differ')
    return z, 100 * (1 - eq / np.maximum.accumulate(eq)).max()


MONDAY = T0 - pd.Timedelta(days=T0.dayofweek)
WEEKS = (T1 - pd.Timedelta(days=1) - MONDAY).days // 7 + 1


def weekly(z, value='net'):
    i = (pd.to_datetime(z.day) - MONDAY).dt.days.to_numpy() // 7
    return np.bincount(i, weights=z[value].to_numpy(float), minlength=WEEKS)


def interval(d, level=95.):
    n = len(d)
    s = np.random.default_rng(1520).integers(n, size=(5000, (n + 3) // 4, 1))
    i = ((s + np.arange(4)) % n).reshape(5000, -1)[:, :n]
    q = (100 - level) / 2
    lo, hi = np.percentile(d[i].mean(axis=1), [q, 100 - q])
    return dict(week=d.mean(), low=lo, high=hi, level=level)


def report(rule, make, events, weight=None):
    """make(event, bp, slip) -> result. Returns normal ledger and one summary row."""
    weight = weight or {}
    row, book = dict(rule=rule), None
    for name, (bp, slip) in COSTS.items():
        items = [(e, make(e, bp, slip), weight.get((e.coin, e.day), 1.)) for e in events]
        z, dd = account(items, bp)
        if name == 'normal':
            book = z
            g = z.net[z.net > 0].sort_values(ascending=False)
            row.update(n=len(z), net=z.net.sum(), dd=dd, per1000=1000 * z.net.sum() / z['size'].sum(),
                       win=100 * (z.net > 0).mean(), ex_pct=z.net.sum() - g.iloc[:-(-len(z) // 20)].sum(),
                       long_net=z.net[z.side == 1].sum(), short_net=z.net[z.side == -1].sum(),
                       y2026=z.net[z.day >= '2026'].sum())
        else:
            row[name] = z.net.sum()
        z, _ = account(items, bp, lambda e: e.day.startswith('2025'))
        w = weekly(z)
        if name == 'normal':
            row['ex2025'] = w.sum()
        if name == 'harsh':
            row['stress'] = w.sum() - np.sort(w[w > 0])[-5:].sum()
    return book, row
