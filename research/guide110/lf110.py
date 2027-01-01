"""Frozen entry pairs. See LF110.md. All times are UTC seconds."""
from collections import Counter, defaultdict
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from random import Random
from statistics import mean
import csv
import json
import math
import sys

H = 3600
DIGEST = '5ff4d95afda25390ede9db1ff2d1b696f4c5dfc58aba0c9531a2556549c115f3'
SPANS = (12, 24, 48)


def replay(t, path, hours):
    entry, stop, side = t['entry'], t['stop'], t['side']
    target = path[0]['target']
    risk = abs(entry-stop)+.0016*entry
    if (side not in (-1, 1) or side*(entry-stop) <= 0 or side*(target-entry) <= 0
            or path[0]['open'] != entry or len(path) < hours):
        raise ValueError('entry mismatch')
    funding = 0.
    for i, b in enumerate(path[:hours]):
        o, high, low, close = (b[k] for k in ('open', 'high', 'low', 'close'))
        if i:
            funding -= side*b['rate']*path[i-1]['close']
        worst, best = (low, high) if side == 1 else (high, low)
        if side*(worst-stop) <= 0:
            px, reason = side*min(side*o, side*stop), 'stop'
            break
        if side*(best-target) >= 0:
            px, reason = target, 'target'
            break
    else:
        px, reason = close, 'time'
    result = dict(exit=px, reason=reason, end=b['ts'], hours=i+1,
                  funding=funding, carry=funding/risk)
    for bp in (8, 14, 16):
        result[bp] = (side*(px-entry)+funding-bp*.0001*(entry+px))/risk
    return result


def checked(t, path):
    if len(path) != 48:
        raise ValueError('path length')
    for i, b in enumerate(path):
        o, hi, lo, c = (b[k] for k in ('open', 'high', 'low', 'close'))
        if (b['ts'] != t['start']+i*H or b['target'] != path[0]['target']
                or not all(math.isfinite(x) for x in b.values())
                or not (0 < lo <= min(o,c) <= max(o,c) <= hi)
                or abs(b['rate']) >= 1):
            raise ValueError('path data')
    pair = {h: replay(t, path, h) for h in SPANS}
    base = pair[12]
    if (base['reason'] != t['reason'] or base['end'] != t['end'] or
            not all(math.isclose(base[k], t[k], rel_tol=1e-11, abs_tol=1e-14)
                    for k in ('exit', 'funding'))):
        raise ValueError(('12h mismatch', t, base))
    return pair


def load(ledger, paths):
    raw = Path(ledger).read_bytes()
    if sha256(raw).hexdigest() != DIGEST:
        raise ValueError('ledger changed')
    trades = {}
    for line in raw.decode().splitlines():
        if line.startswith('FILL '):
            _, symbol, year, data = line.split(' ', 3)
            t = json.loads(data)
            if t['lane'] == 'flush':
                key = symbol, t['start']
                if key in trades:
                    raise ValueError('duplicate fill')
                trades[key] = t
    grouped = defaultdict(list)
    with open(paths, newline='') as f:
        for b in csv.DictReader(f):
            key = b['symbol'], int(b['start'])
            grouped[key].append({k:float(b[k]) for k in
                                 ('ts','open','high','low','close','rate','target')})
    if len(trades) != 76 or grouped.keys() != trades.keys():
        raise ValueError('unmatched paths')
    rows = []
    for (symbol, start), t in sorted(trades.items()):
        day = datetime.fromtimestamp(start, timezone.utc).date()
        pair = checked(t, sorted(grouped[symbol,start], key=lambda x:x['ts']))
        pair.update(day=day, year=day.year, symbol=symbol, start=start, side=t['side'])
        rows.append(pair)
    return rows


def differences(rows, h, field=8):
    return [r[h][field]-r[12][field] for r in rows]


def clusters(rows, h, field):
    grouped = defaultdict(list)
    for r, value in zip(rows, differences(rows, h)):
        grouped[r[field]].append(value)
    return grouped


def bootstrap(days):
    rng = Random(110)
    samples = [(sum(values), len(values)) for _, values in sorted(days.items())]
    stats = []
    for _ in range(10000):
        draw = rng.choices(samples, k=len(samples))
        stats.append(sum(x for x,n in draw)/sum(n for x,n in draw))
    stats.sort()
    return stats[249], stats[9749]


def overlap(rows, h):
    occupied = {}
    count = 0
    for r in sorted(rows, key=lambda x:x['start']):
        key = r['symbol']
        count += r['start'] <= occupied.get(key, -1)
        occupied[key] = max(occupied.get(key, -1), r[h]['end'])
    return count


def report(rows):
    print('\n## LF21–26 · Gleiche Einstiege, unterschiedliche Zeitstopps\n')
    print(f"{len(rows)} Zwölfstunden-Ergebnisse reproduziert. Angaben in R je Position.\n")
    print('| Stunden | Stopp | Ziel | Zeit | Mittel 8 bp | 14 bp | 16 bp | Δ 8 bp | Δ 16 bp | Überlappungen |')
    print('|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|')
    for h in SPANS:
        c = Counter(r[h]['reason'] for r in rows)
        values = [mean(r[h][bp] for r in rows) for bp in (8,14,16)]
        values += [mean(differences(rows,h,bp)) for bp in (8,16)]
        print('|',h,'|',c['stop'],'|',c['target'],'|',c['time'],'|',
              ' | '.join(f'{v:+.4f}' for v in values),'|',overlap(rows,h),'|')
    for h in SPANS[1:]:
        overlaps = {s:overlap([r for r in rows if r['symbol'] == s],h)
                    for s in sorted({r['symbol'] for r in rows})}
        detail = ', '.join(f'{s} ({n})' for s,n in overlaps.items() if n)
        print(f'\nÜberschneidungen bei {h} h je Symbol — {detail or "keine"}.')
    subset = [r for r in rows if r[12]['reason'] == 'time']
    for h in SPANS[1:]:
        d = differences(subset,h)
        print(f'\n{h} h bei {len(d)} ursprünglichen Zeitstopps. '
              f'{sum(x>0 for x in d)} besser, {sum(x<0 for x in d)} schlechter. '
              f'Im Mittel {mean(d):+.4f} R, davon Funding {mean(differences(subset,h,"carry")):+.5f} R. '
              f'Zusätzliche Haltedauer {mean(differences(subset,h,"hours")):.2f} Stunden.')
    print('\n## LF27–30 · Stabilität\n')
    print('| Gruppe | Anzahl | Δ 24 h je Position | Δ 48 h je Position |')
    print('|---|---:|---:|---:|')
    for key in ('year', 'side'):
        for val in sorted({r[key] for r in rows}):
            part = [r for r in rows if r[key] == val]
            label = {1:'Long', -1:'Short'}.get(val, val)
            print('|',label,'|',len(part),'|',' | '.join(
                f'{mean(differences(part,h)):+.4f}' for h in (24,48)),'|')
    for h in SPANS[1:]:
        days = clusters(rows,h,'day')
        a,b = bootstrap(days)
        print(f'\n{h} h gegenüber 12 h. Mittel der {len(days)} Tagesmittel '
              f'{mean(map(mean,days.values())):+.4f} R. Bootstrap pro Position '
              f'[{a:+.4f}, {b:+.4f}] R.')
        for field in ('day','symbol'):
            groups = clusters(rows,h,field)
            best = max(groups, key=lambda k:sum(groups[k]))
            other = [x for k,xs in groups.items() if k != best for x in xs]
            print(f'Ohne {best} bleiben {mean(other):+.4f} R je Position.')


if __name__ == '__main__':
    root = Path(__file__).resolve().parent
    ledger = root.parent/'guide20'/'ledger.txt'
    if not ledger.exists():
        ledger = root/'ledger.txt'
    report(load(sys.argv[1] if len(sys.argv)>1 else ledger,
                sys.argv[2] if len(sys.argv)>2 else root/'paths.csv'))
