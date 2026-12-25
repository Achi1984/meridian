"""Deterministic replay of the frozen rules M15.70 and M15.71.

Usage: python replay91.py EVENTS.json.gz OUT_FOLDER
Writes signals.csv, ledger_70.csv, ledger_71.csv and report.json. The whole period is
recomputed on every run, so a restart can never book a trade twice.
"""
import gzip, hashlib, json, math, sys
from pathlib import Path
HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / 'm1580'))
import engine80
from engine80 import *

CLASSES = HERE / 'classes.csv'
# The frozen engine keeps its rules; only its calendar is extended for 2027 and 2028.
engine80.T1 = pd.Timestamp('2029-02-01')


def engine_hash():
    return hashlib.sha256((HERE.parent / 'm1580/engine80.py').read_bytes()).hexdigest()


def squeeze_exit(bars, oi, rates):
    """M15.57 guard: first hour whose open closes the short, 120 without a warning."""
    for h in range(4, 120):
        prev, now = oi[h - 3], oi[h]
        known = [v for t, _, v, _ in rates if t < h]
        if not known or prev is None or now is None or min(prev, now) <= 0: continue
        if bars[h] is None or bars[h - 3] is None: continue
        if bars[h][0] * 20 >= bars[h - 3][0] * 21 and now < prev and known[-1] <= 0:
            return h + 1
    return 120


def decide(x, classes):
    """(status, side, volume, guard). Status 'signal' or the reason for no entry."""
    kind = classes.get((x['coin'], x['first']))
    if kind is None: return 'unclassified', 0, 0., 120
    if kind != 'crypto': return kind, 0, 0., 120
    day, age = x['day'], x['age']
    need = [x['daily'].get(shift(day, -j)) for j in range(1, age + 1)]
    if any(v is None or not v[0] > 0 for v in need) or x['bars'][0] is None: return 'missing_price', 0, 0., 120
    if not any(r[0] <= 0 for r in x['rates']): return 'missing_funding', 0, 0., 120
    volume = float(np.mean([need[j - 1][1] for j in range(2, 7)]))
    if age == 7:
        v = [need[j - 1][1] for j in range(2, 7)]
        if min(v) <= 0: return 'missing_volume', 0, volume, 120
        if v[0] < np.median(v[1:]): return 'volume_filter', 0, volume, 120
        side = -1
    else:
        o = [n[0] for n in need[:21]]
        side = 1 if o[0] > max(o[1:]) else -1
    # Guard only when OKX listed before the entry and on another day than Binance.
    ok = x['okx']; guard = 120
    if side == -1 and ok and ok != x['first'] and (ok == 'earlier' or ok < day):
        guard = squeeze_exit(x['bars'], x['oi'], x['rates'])
    return 'signal', side, volume, guard


def to_event(x, side, volume, guard):
    a = np.array([b if b else [np.nan] * 4 for b in x['bars']], float)
    fund = np.zeros(121)
    apply_funding(fund, x['rates'], a[0, 0], a[:, 0], checked=0)
    return Event(x['coin'], x['day'], x['age'], side, guard, a, fund, volume, extra=dict(exit=a[120, 0], core=True))


def gap_safe(rule):
    """A position is never dropped because of later gaps.

    Exits before the first missing hour count as usual. Otherwise the position closes
    at the last known close, flagged as data_end.
    """
    def run(e, bp, slip):
        bad = np.flatnonzero(~(np.isfinite(e.ohlc).all(axis=1) & np.isfinite(e.fund)))
        if not len(bad): return rule(e, bp, slip)
        k = int(bad[0]); last = e.ohlc[k - 1, 3]
        a, f = e.ohlc.copy(), e.fund.copy(); a[k:], f[k:] = last, 0.
        r = rule(Event(e.coin, e.day, e.age, e.side, min(e.guard, k), a, f, e.volume, extra=dict(e.extra, exit=last)), bp, slip)
        return dict(r, reason='data_end') if r['hour'] == k and e.guard > k else r
    return run


plain = gap_safe(lambda e, bp, s: simulate(e, bp, s, e.guard))
split = gap_safe(thirds)


def replay(data, classes):
    log, events, seen = [], [], set()
    for x in data['events']:
        key = x['coin'], x['age']
        if key in seen: raise ValueError(f'duplicate {key}')
        seen.add(key)
        status, side, volume, guard = decide(x, classes)
        log.append(dict(coin=x['coin'], day=x['day'], age=x['age'], status=status, side=side, volume=volume, okx=x['okx'] or '', guard=guard))
        if status == 'signal': events.append(to_event(x, side, volume, guard))
    events.sort(key=lambda e: (e.day, -e.volume, e.coin))
    books = {}
    for name, rule in (('70', plain), ('71', split)):
        books[name] = {}
        for cost, bp in (('normal', 7), ('double', 14)):
            items = [(e, rule(e, bp, 0), 1.) for e in events]
            books[name][cost] = account(items, bp)
    return pd.DataFrame(log), books


def check_lock(data, config):
    """The header and every single event must respect the lock."""
    from collect91 import allowed
    from datetime import date
    first = date.fromisoformat(data['first_entry'])
    for d in [first] + [date.fromisoformat(x['day']) for x in data['events']]:
        cut = allowed(d, config)
        if d < first or cut and d >= cut: raise PermissionError(f'{d} is outside the allowed period')
    if first < date(2027, 1, 1) and data['last_month'] > '2026-11': raise PermissionError('rehearsals end with November 2026')


def main(source, out):
    data = json.loads(gzip.decompress(Path(source).read_bytes()))
    config = json.loads((HERE / 'config.json').read_text())
    check_lock(data, config)
    if engine_hash() != config['engine_sha256']: raise RuntimeError('engine80.py differs from the frozen version')
    classes = pd.read_csv(CLASSES).set_index(['coin', 'first'])['class'].to_dict()
    log, books = replay(data, classes)
    out = Path(out); out.mkdir(exist_ok=True, parents=True)
    log.to_csv(out / 'signals.csv', index=False, float_format='%.6f')
    done = len(books['71']['normal'][0])
    rep = dict(period=[data['first_entry'], data['last_month']], status=log.status.value_counts().to_dict(),
               unclassified=sorted(log.coin[log.status == 'unclassified'].unique()), trades=done,
               decision_due=done >= config['decision_trades'])
    # Interim results stay out of the report so that they cannot steer the rules.
    if rep['decision_due'] or data['first_entry'] < '2027':
        for n, b in books.items():
            rep['M15.' + n] = dict(net=b['normal'][0].net.sum(), dd=b['normal'][1], double=b['double'][0].net.sum())
    for n, b in books.items():
        b['normal'][0].to_csv(out / f'ledger_{n}.csv', index=False, float_format='%.8f')
    (out / 'report.json').write_text(json.dumps(rep, indent=1, ensure_ascii=False) + '\n')
    print(json.dumps(rep, indent=1, ensure_ascii=False))


if __name__ == '__main__':
    main(*sys.argv[1:])
