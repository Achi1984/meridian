"""Independent, offline PF173 reconciliation using settlement events."""
import csv
import hashlib
import heapq
from collections import defaultdict
from math import fsum
from pathlib import Path


def source():
    root = Path(__file__).resolve().parents[1]
    paths = [('guide610/trades.csv', 'WLD'), ('guide660/SOL.csv', 'SOL'),
             ('guide710/trades.csv', None)]
    for name, coin in paths:
        with (root / name).open(newline='') as stream:
            for row in csv.DictReader(stream):
                if 'mix' in row['modes'].split('+'):
                    row.setdefault('coin', coin)
                    row.setdefault('window', row.get('year'))
                    yield row


def verify(windows):
    tickets = [r for r in source() if r['window'] in windows]
    tickets.sort(key=lambda r: (int(r['start']), r['coin'] != 'WLD'))
    book = {}
    expiry = []
    results = defaultdict(list)
    fills = hashlib.sha256()
    for r in tickets:
        t = int(r['start'])
        coin = r['coin']
        while expiry and expiry[0][0] <= t:
            _, released = heapq.heappop(expiry)
            del book[released]
        if coin in book:
            continue
        day = t // 86400
        def trailing(symbol):
            return fsum(v for d in range(day-30, day)
                        for v in results.get((symbol, d), ()))
        other = {'SOL': 'WLD', 'WLD': 'SOL'}[coin]
        size = float(r['size'])
        if trailing(coin) < trailing(other):
            size /= 2
        if sum(book.values()) + size > 100:
            continue
        book[coin] = size
        if r['kind'] == 'miss':
            heapq.heappush(expiry, (t + 60, coin))
            continue
        assert r['kind'] in ('active', 'maker')
        end = int(r['end'])
        heapq.heappush(expiry, (end, coin))
        e, x, f = map(float, [r['entry'], r['exit'], r['funding']])
        units = size / e
        gross = units * (int(r['side']) * (x - e) + f)
        expense = (size * (5 if r['kind'] == 'maker' else 11)
                   + units * x * 11) / 10000
        results[coin, end // 86400].append(gross - expense)
        fills.update(f'{t}:{coin}:{size:.8f}\n'.encode('ascii'))
    pnl = [value for entries in results.values() for value in entries]
    return len(pnl), fsum(pnl), fills.hexdigest()


if __name__ == '__main__':
    years = ('2024', '2025', '2026')
    for panel in [years, *((year,) for year in years), ('23', 'D24', 'D25')]:
        print('+'.join(panel), *verify(panel))
