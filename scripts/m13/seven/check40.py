"""Read-only independent fill audit for #2366. No account engine imports."""
import csv
import gzip
import json
import math
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODES = ('base', 'squeeze', 'volume', 'oi', 'funding', 'all', 'tight', 'wide')


def distance(mode):
    if mode not in MODES:
        raise ValueError(mode)
    return {'tight': .05, 'wide': .15}.get(mode, .10)


def exit_at(bars, final, mode):
    limit = bars[0][0] * (1 + distance(mode))
    for n, (opening, high, _, close, *_) in enumerate(bars, 1):
        next_open = bars[n][0] if n < len(bars) else final
        if high >= limit * (1 - 1e-13):
            return n, 'stop', max(limit, opening, next_open)
        if mode == 'squeeze' and 60 <= n < len(bars) and close >= 1.05 * bars[n-60][0]:
            old = math.fsum(r[4] for r in bars[n-30:n-15])
            new = math.fsum(r[4] for r in bars[n-15:n])
            if old > 0 and new >= 2 * old:
                return n, 'squeeze', next_open
    return len(bars), 'time', final


def funding(rates, minutes, units):
    previous = None
    cash = 0.
    for h, interval, rate, mark in rates:
        if h < 0 or h > 120:
            continue
        if h == 0 and previous is None:
            previous = 0
            continue
        if (previous is None or interval not in (1, 2, 4, 8)
                or h-previous != interval or not mark or not mark > 0):
            raise ValueError('funding gap')
        if h*60 <= minutes:
            cash += rate * mark * units
        previous = h
    if previous != 120:
        raise ValueError('incomplete funding')
    return cash


def same(x, y, label):
    if not math.isclose(float(x), y, abs_tol=1e-7, rel_tol=0):
        raise ValueError((label, x, y))


def check(row, bars, final, rates):
    mode, bp = row['mode'], int(row['bp'])
    n, reason, price = exit_at(bars, final, mode)
    # The portfolio supplies breach timing. Reprice the forced exit independently.
    # At a tie the book already marks this position at its scheduled fill.
    minute = int(row['minutes'])
    if row['reason'] in ('day', 'peak', 'liquidation') and 0 <= minute <= n:
        if minute < n:
            price = bars[minute][0]
        n, reason = minute, row['reason']
    if (n, reason) != (int(row['minutes']), row['reason']):
        raise ValueError(('exit', n, reason, row))
    size = float(row['amount'])
    if bp not in (10, 20) or not 0 < size <= 100:
        raise ValueError('size or costs')
    units = size/bars[0][0]
    charges = (size + price*units) * bp/10000
    paid = funding(rates, n, units)
    d = distance(mode)
    penalty = .005 * units * price if reason == 'liquidation' else 0.
    expected = dict(planned=size*(d+(2+d)*bp/10000), fees=charges, funding=paid,
                    penalty=penalty, net=size-units*price-charges+paid-penalty)
    for k, v in expected.items():
        same(row[k], v, (row['coin'], row['day'], mode, bp, k))


def audit(root=HERE.parent, folder=HERE):
    grouped = defaultdict(list)
    unique = set()
    counts = Counter()
    needed = set()
    with (folder/'fills.csv').open() as f:
        for r in csv.DictReader(f):
            coin = r['coin']
            day = date.fromisoformat(r['day'])
            end = day + timedelta(days=5)
            if day < date(2021, 12, 1) or end >= date(2026, 12, 1):
                raise ValueError('outside study')
            key = coin, str(day)
            book = r['mode'], int(r['bp'])
            if (book, key) in unique:
                raise ValueError('duplicate fill')
            unique.add((book, key))
            counts[book] += 1
            grouped[key].append(r)
            needed.update((coin, str(d)) for d in (day, end))
    if set(counts) != {(m, k) for m in MODES for k in (10, 20)}:
        raise ValueError('missing or unexpected books')
    daily, rates = {}, {}
    for i in range(8):
        with (root/f'days{i}.csv').open() as f:
            for coin, day, px, *_ in csv.reader(f):
                if (coin, day) in needed:
                    daily[coin, day] = float(px)
        with (root/f'extra{i}.jsonl').open() as f:
            for coin, day, *_, events in map(json.loads, f):
                if (coin, day) in grouped:
                    rates[coin, day] = events
    for i in range(8):
        with gzip.open(folder/f'raw{i}.gz', 'rt') as f:
            for coin, day, bars, _, _, err in map(json.loads, f):
                key = coin, day
                if key not in grouped:
                    continue
                if err or len(bars) != 7200 or bars[0][0] != daily[key]:
                    raise ValueError(('path', key))
                final = daily[coin, str(date.fromisoformat(day) + timedelta(days=5))]
                for r in grouped.pop(key):
                    check(r, bars, final, rates[key])
    if grouped:
        raise ValueError(('missing paths', list(grouped)))
    return counts


if __name__ == '__main__':
    counts = audit()
    print(len(counts), 'books verified,', sum(counts.values()), 'fills')
