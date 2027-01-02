"""Reconcile Guide460 PF111, produce UTC realised weekly leg returns.
From a Meridian checkout, run in research/ttf330:
git show 3b6e6f41eb6fd96b3a36dec01ee0d7f1773474ca:research/guide260/entries.csv > entries.csv
python legs330.py
Fetch PR #3722 first if necessary. No network access from Python.
"""
import csv
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from pathlib import Path
from math import fsum

DIGEST = '253724f6302b59b17457a23a9d71465b134be9be0c4f8128bc934ac3d0d31358'
WEEK = timedelta(days=7)


def trades(path='entries.csv'):
    data = Path(path).read_bytes()
    if sha256(data).hexdigest() != DIGEST:
        raise ValueError('Guide260 input mismatch')
    legs = {'ALGO': [], 'WLD': []}
    for r in csv.DictReader(data.decode().splitlines()):
        if r['name'] == 'A240':
            continue
        key = {'A120': 'ALGO', 'WLD': 'WLD'}[r['name']]
        a, b = int(r['start']), int(r['end'])
        x, y = float(r['entry']), float(r['exit'])
        gain = int(r['side']) * (y - x) + float(r['funding'])
        fee = .0011 * (x + y)
        if b < a or (legs[key] and legs[key][-1][1] > a):
            raise ValueError('overlap or unordered ledger')
        legs[key].append((a, b, .1 * (gain - fee) / x, .1 * (gain - 3 * fee) / x))
    for k, n, total in [('ALGO', 267, -18.353), ('WLD', 1211, 32.122)]:
        if len(legs[k]) != n or round(1000 * fsum(t[2] for t in legs[k]), 3) != total:
            raise ValueError('PF111 control failed')
    return legs


def weekly(weekday=0, path='entries.csv'):
    # Additive closed P&L in [start,end), scaled against a fresh 1000 per week.
    # open_* flags disallow interpreting this as executable mark-to-market.
    legs = trades(path)
    for year in (2024, 2025, 2026):
        d = datetime(year, 1, 1, tzinfo=timezone.utc)
        d += timedelta(days=(weekday - d.weekday()) % 7)
        while d + WEEK <= datetime(year, 12, 1, tzinfo=timezone.utc):
            lo, hi = d.timestamp(), (d + WEEK).timestamp()
            def carried(t):
                return '+'.join(k for k, vals in legs.items() if any(a < t <= b for a,b,*_ in vals))
            out = {'week': d.date().isoformat()}
            for j, suffix in [(2,''), (3,'3')]:
                for k, vals in legs.items():
                    out[k + suffix] = fsum(v[j] for v in vals if lo <= v[1] < hi)
            yield dict(out, open_start=carried(lo), open_end=carried(hi))
            d += WEEK


if __name__ == '__main__':
    rows = list(weekly())
    with open('market330.csv','w',newline='') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
