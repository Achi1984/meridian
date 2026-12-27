"""Independent settlement replay. Python 3.11+, no network or other project imports.

python check235.py scripts/m19100 path/to/portfolio235.csv
"""
import csv
import hashlib
import io
import sys
import time
from collections import defaultdict
from datetime import date, datetime, timedelta
from decimal import Decimal as D
from itertools import product
from pathlib import Path

# Frozen handoff inputs, SHA-256 after universal newline conversion.
SHA = {
    'flows_Binance_14_215.csv': '59746f284e118e27cb4ad33957483fc5245efbb8e299a359157851a760f58542',
    'flows_ETH_220.csv': 'b9d9e6d18f8826b6b5081c06306373a50c24774153560bc7e20bbdfe73cc8e4c',
    'flows_Binance_7_215.csv': 'e0e5288e2b109b8775f532ec140fc6b6b0f98b5df6eb7c58ade045582e0e460f',
    'flows_early_14_215.csv': 'c1dc4e08b69367e88576992eded84dc2795787d611ee65dbcc83597221d4246d',
    'flows_BTC_220.csv': '272a87f742435a1dd21b228449f79168fd5cf144ca22ab51e1b24b8599f30d66',
    'flows_early_7_215.csv': '4ba0cda7ba069245d73c180247b3b1172af1d71454431e9ce6a378e76da75138',
    'flows_OKX_14_215.csv': '043e47723ec287661c5b88c34461d8c38aa351db7e13777de5b66881acf3bfca',
    'flows_OKX_7_215.csv': 'd2f81f0c5c3561630a676a8709c2b92ad8260e2224baf04749c08d28c5badfbf',
    'cascadetrades225.csv': '67e9f2063269abcbb4d5d1bf6d7a10bd9cdd9022dd9fb50d0802ecb5897c3156',
}


def frozen(root):
    data = {}
    for name, digest in SHA.items():
        if time.time() >= 1798758000:
            raise RuntimeError("cutoff")
        content = (root / name).read_text(encoding='utf8')
        if hashlib.sha256(content.encode()).hexdigest() != digest:
            raise ValueError(f'Input differs from frozen handoff: {name}')
        data[name] = list(csv.DictReader(io.StringIO(content)))
    return data


def week(day):
    # Ordinal 1 was a Monday. Integer bins cross calendar years continuously.
    return (day.toordinal() - 1) // 7


def stress(active):
    if len(active) <= 5:
        return None
    return sum(active.values()) - sum(sorted(active.values())[-5:])


def replay(begin, end, basis, addon):
    x, y = defaultdict(D), defaultdict(D)
    simultaneous = defaultdict(D)
    for book, rows in [(x, basis), (y, addon)]:
        for tick, amount in rows:
            day = (datetime(1970, 1, 1) + timedelta(milliseconds=tick)).date()
            if not begin <= day <= end or not amount.is_finite():
                raise ValueError((day, amount))
            book[week(day)] += amount
            simultaneous[tick] += amount
    cash = peak = D(1000)
    dd = D(0)
    for tick in sorted(simultaneous):
        cash += simultaneous[tick]
        peak = max(peak, cash)
        dd = max(dd, (peak - cash) * 100 / peak)
    both = {w: x.get(w, 0) + y.get(w, 0) for w in x.keys() | y.keys()}
    if not x or not y or sum(both.values()) != cash - 1000:
        raise ValueError('missing leg or settlement imbalance')
    n = week(end) - week(begin) + 1
    sx, sy = sum(x.values()), sum(y.values())
    xx = n * sum(v*v for v in x.values()) - sx*sx
    yy = n * sum(v*v for v in y.values()) - sy*sy
    xy = n * sum(v*y.get(w, 0) for w, v in x.items()) - sx*sy
    return dict(correlation=xy/(xx*yy).sqrt() if xx and yy else None,
                contribution=sum((y.get(w, 0) for w, v in x.items() if v < 0), D(0)),
                net=cash-1000, dd_pct=dd, no5=stress(both), no5extra=stress(y))


def cases(data):
    for era, bp, base, extra in product(('early', 'Binance', 'OKX'), ('7', '14'),
                                        ('algo', '183'), ('BTCcarry', 'ETHcarry', 'BTCproxy', 'ETHproxy')):
        period, start, end = (('2022-23', date(2022, 1, 29), date(2023, 12, 31))
                              if era == 'early' else ('2024-26', date(2024, 1, 29), date(2026, 11, 30)))
        basis = [(int(r['exit_ms']), D(r['pnl'])) for r in data[f'flows_{era}_{bp}_215.csv']
                 if r['base'] == base + '_half']
        symbol = extra[:3]
        if extra.endswith('carry'):
            addon = [(int(r['exit_ms']), D(r['net'])/2) for r in data[f'flows_{symbol}_220.csv']
                     if r['era'] == period and r['bp'] == bp]
        else:
            addon = [(int(r['exit_ms']), D(r['pnl'])/2) for r in data['cascadetrades225.csv']
                     if r['period'] == period and r['bp'] == bp and r['symbol'] == symbol]
        yield (era, bp, base, extra), replay(start, end, basis, addon)


def check(root, report):
    expected = dict(cases(frozen(root)))
    if time.time() >= 1798758000:
        raise RuntimeError("cutoff")
    with report.open(encoding='utf8', newline='') as stream:
        for row in csv.DictReader(stream):
            key = tuple(row[c] for c in ('era', 'bp', 'base', 'extra'))
            for field, value in expected.pop(key).items():
                actual = row[field]
                if value is None:
                    valid = actual in ('', 'NA')
                else:
                    valid = D(actual).is_finite() and abs(D(actual) - value) <= D('0.000000501')
                if not valid:
                    raise ValueError((key, field, actual, value))
    if expected:
        raise ValueError(f'Missing {len(expected)} scenarios')
    print('9 frozen files, 48 scenarios, 288 checks passed')


if __name__ == '__main__':
    check(*map(Path, sys.argv[1:]))
