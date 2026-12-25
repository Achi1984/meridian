"""M15.94, plan #2520: frozen M15.71 on coins never listed on Binance futures.

Usage: python run94.py RAW1594.jsonl.gz
"""
import csv, gzip, hashlib, json, sys
from datetime import date, timedelta
from pathlib import Path
sys.path.insert(0, '../m1591')
from replay91 import *
from replay91 import decide, to_event, plain, split, engine_hash

FLAT = {-1: 1.02, 1: 2.39}      # funding allowance per trade in USDT
DAY = timedelta(days=1)


def build(days, coin, first, age, last):
    """The same event layout as collect91, made from one coin's daily bars."""
    f = date.fromisoformat(first); d = f + age * DAY
    get = lambda i: days.get(str(d + i * DAY))
    daily = {str(d - j * DAY): get(-j)[:2] for j in range(1, age + 1) if get(-j)}
    # Quiet hours carry the last price already known, never a later one.
    before = get(-1)
    path, prev = [], next((b[3] for b in reversed(before[2]) if b), None) if before else None
    for i in range(5):
        x = get(i)
        for b in (x[2] if x else [None] * 24):
            if b: prev = b[3]
            elif x and prev:
                b = [prev] * 4
            path.append(b)
    end = get(5)
    last_price = end[2][0][0] if end and end[2][0] else prev
    path.append([last_price] * 4 if end else None)
    return dict(coin=coin, first=first, age=age, day=str(d), daily=daily, bars=path,
                rates=[[h, 8, 0., 1.] for h in range(0, 121, 8)], okx=None, oi=[None] * 120)


def block(z, seed=1594):
    """One-sided 95 % bound of the mean net per trade, circular four-week blocks of entry weeks."""
    first = pd.to_datetime(z.day).min().to_period('W').start_time
    w = ((pd.to_datetime(z.day) - first).dt.days // 7).to_numpy(); n = w.max() + 1
    if n < 8: return np.nan, np.nan         # too short for four-week blocks
    s, c = np.bincount(w, z.net, n), np.bincount(w, minlength=n)
    i = ((np.random.default_rng(seed).integers(n, size=(5000, (n + 3) // 4, 1)) + np.arange(4)) % n).reshape(5000, -1)[:, :n]
    m = s[i].sum(1) / np.maximum(c[i].sum(1), 1)
    return np.percentile(m, 5), np.percentile(m, 95)


def main(raw):
    config = json.load(open('../m1591/config.json'))
    assert engine_hash() == config['engine_sha256']
    data = {}
    with gzip.open(raw, 'rt') as f:
        for coin, day, x in map(json.loads, f):
            if x: data.setdefault(coin, {})[day] = x
    log, events = [], []
    for r in csv.DictReader(open('coins.csv')):
        for age in (7, 30):
            x = build(data.get(r['coin'], {}), r['coin'], r['first'], age, r['last'])
            status, side, volume, guard = decide(x, {(r['coin'], r['first']): 'crypto'})
            log.append(dict(coin=r['coin'], day=x['day'], age=age, status=status, side=side, volume=volume))
            if status == 'signal': events.append(to_event(x, side, volume, 120))
    events.sort(key=lambda e: (e.day, -e.volume, e.coin))
    pd.DataFrame(log).to_csv('signals.csv', index=False, float_format='%.2f')
    vol = {(e.coin, e.day): e.volume for e in events}; rows = []
    def book(rule, ev, bp=7, slip=0, flat=FLAT):
        z, dd = account([(e, rule(e, bp, slip), 1.) for e in ev], bp)
        z['funding'] = [flat[s] if isinstance(flat, dict) else flat for s in z.side]; z['net'] -= z.funding
        eq = CASH + z.sort_values('day').net.cumsum(); return z, dd
    def row(name, rule, ev, **k):
        z, dd = book(rule, ev, **k)
        if not len(z): return
        g = z.net[z.net > 0].sort_values(ascending=False); lo, hi = block(z)
        rows.append(dict(case=name, n=len(z), net=z.net.sum(), mean=z.net.mean(), low90=lo, high90=hi, sd=z.net.std(), dd=dd, win=100 * (z.net > 0).mean(),
                         ex_pct=z.net.sum() - g.iloc[:-(-len(z) // 20)].sum()))
        return z
    z71 = row('M15.71 HAUPTTEST', split, events); z71.to_csv('ledger_71.csv', index=False, float_format='%.6f')
    row('M15.71 doppelte Kosten', split, events, bp=14)
    row('M15.71 Funding 5 USDT', split, events, flat=5.)
    row('M15.71 ohne Fundingabzug', split, events, flat=0.)
    row('M15.71 50 bp je Stopp', split, events, slip=50)
    z70 = row('M15.70', plain, events); z70.to_csv('ledger_70.csv', index=False, float_format='%.6f')
    row('M15.70 doppelte Kosten', plain, events, bp=14)
    row('M15.71 nur Tag 7', split, [e for e in events if e.age == 7])
    row('M15.71 nur Tag 30 Short', split, [e for e in events if e.age == 30 and e.side == -1])
    row('M15.71 nur Tag 30 Long', split, [e for e in events if e.side == 1])
    row('M15.71 Umsatz ab 1 Mio.', split, [e for e in events if e.volume >= 1e6])
    for y in range(2021, 2026): row(f'M15.71 {y}', split, [e for e in events if e.day[:4] == str(y)])
    t = pd.DataFrame(rows); t.to_csv('results.csv', index=False, float_format='%.4f')
    print(pd.DataFrame(log).status.value_counts().to_dict()); pd.set_option('display.width', 200); print(t.round(2).to_string(index=False))
    a, b = t.iloc[0], t.iloc[1]
    print('bestanden' if a.low90 > 0 and b.net > 0 and a.dd < 20 else 'klar gescheitert' if a['mean'] <= 0 else 'Vorzeichen bestätigt, Nachweis offen')


if __name__ == '__main__':
    main(sys.argv[1])
