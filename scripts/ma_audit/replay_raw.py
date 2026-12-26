"""Offline MA01 replay for #2526. No writes or downloads. Run with raw1594.jsonl.gz."""
import argparse
import csv
import gzip
import hashlib
import io
import json
import sys
from datetime import date

from audit import ROOT, check, read, require

ARCHIVE = '55275fb30da01cd8227e61a5e26aa963fb5af6a12e87f257024f3aaaaa14a44a'
PINS = {
    'm1580/engine80.py': 'f9d618dd39450187f2ef6ff1aa272b2ce93dac0d372b25743f54704ae28990e6',
    'm1591/replay91.py': '6b2296b67d6864ceff976de1ac5babcdcede76a627438704ace6806249a851dc',
    'm1594/run94.py': '07577e6c8f9c7941c7b39200e9162b66c8cb9c85f3200b77c5628f2da7044536',
    'm1594/coins.csv': 'fe0fed4d369cffdf3577697a8f91f3d9a987402f746f5e1d79487cc40e597618',
}
for name, digest in PINS.items():
    require(hashlib.sha256((ROOT.parent / name).read_bytes()).hexdigest() == digest, name)

# Legacy scripts use working-directory-relative imports. Preload the pinned modules.
original = sys.path[:]
try:
    sys.path[:0] = [str(ROOT.parent / p) for p in ('m1580', 'm1591', 'm1594')]
    import replay91
    import run94
finally:
    sys.path[:] = original

CASES = {
    'M15.70': (replay91.plain, 7, 0, 0),
    'M15.71 HAUPTTEST': (replay91.split, 7, 0, 0),
    'M15.70 doppelte Kosten': (replay91.plain, 14, 0, 0),
    'M15.71 doppelte Kosten': (replay91.split, 14, 0, 0),
    'M15.71 50 bp je Stopp': (replay91.split, 7, 50, 0),
    'M15.71 Umsatz ab 1 Mio.': (replay91.split, 7, 0, 1_000_000),
}


def load_archive(path):
    with gzip.open(path, 'rb') as src:
        raw = src.read()
    require(hashlib.sha256(raw).hexdigest() == ARCHIVE, 'raw1594 digest mismatch')
    days = {}
    for line in raw.splitlines():
        coin, day, value = json.loads(line)
        require(date.fromisoformat(day).year <= 2026, 'outside sample')
        if value:
            days.setdefault(coin, {})[day] = value
    return days


def events_for(days, coins):
    events, signals = [], []
    for c in coins:
        coin, first = c['coin'], c['first']
        for age in (7, 30):
            x = run94.build(days.get(coin, {}), coin, first, age, c['last'])
            status, side, volume, guard = replay91.decide(x, {(coin, first): 'crypto'})
            signals.append(dict(coin=coin, day=x['day'], age=str(age), status=status,
                                side=str(side), volume=f'{volume:.2f}'))
            if status == 'signal':
                events.append(replay91.to_event(x, side, volume, guard))
    return sorted(events, key=lambda e: (e.day, -e.volume, e.coin)), signals


def simulate(events, name):
    rule, bp, slip, threshold = CASES[name]
    items = [(e, rule(e, bp, slip), 1.) for e in events if e.volume >= threshold]
    book, dd = replay91.account(items, bp)
    book['funding'] = book.side.map(run94.FLAT)
    book['net'] -= book.funding
    return book, dd  # Historical DD excludes the flat funding charge.


def verify(path):
    data = read()
    with (ROOT / 'coins.csv').open() as f:
        events, signals = events_for(load_archive(path), csv.DictReader(f))
    require(signals == data['signals'], 'signal mismatch')
    results = {r['case']: r for r in data['results']}
    for name in CASES:
        book, dd = simulate(events, name)
        if name in ('M15.70', 'M15.71 HAUPTTEST'):
            csv_text = book.to_csv(index=False, float_format='%.6f')
            require(list(csv.DictReader(io.StringIO(csv_text))) == data['ledger_' + name[4:6]],
                    name + ': ledger mismatch')
        case = results[name]
        check(case, book.astype(str).to_dict('records'))
        require(f'{dd:.4f}' == case['dd'], name + ': DD before funding')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive')
    try:
        verify(parser.parse_args().archive)
    except (OSError, EOFError, ValueError) as exc:
        parser.error(str(exc))
    print('M15.94: signals, both ledgers and six summaries reproduced. DD before funding.')
