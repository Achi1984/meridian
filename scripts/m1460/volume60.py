"""M14.58, descriptive only. Signals depend exclusively on completed UTC weeks."""
import csv
from collections import defaultdict
from datetime import datetime, date, timedelta, timezone
from math import fsum, isfinite
from pathlib import Path
from statistics import median
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'm1445'))
from walk import EARLY, LATE, data, write


def daily(roots, basket):
    totals = defaultdict(dict)
    for month in EARLY + LATE:
        if not '2022-11' <= month <= '2026-11':
            continue
        start, _, _, quotes = data(roots, basket, month)
        first = datetime.fromtimestamp(start/1000, timezone.utc).date()
        for coin, series in quotes.items():
            for i in range(0, len(series), 96):
                bars = series[i:i+96]
                if len(bars) != 96 or not all(isfinite(x) and x >= 0 for x in bars):
                    continue
                totals[coin][first + timedelta(days=i//96)] = fsum(bars)
    return totals


def prior_ratio(totals, monday):
    if monday.weekday() != 0:
        raise ValueError('expected Monday')
    days = [monday - timedelta(days=i) for i in range(1,36)]
    ratios = []
    for q in totals.values():
        if all(d in q for d in days):
            baseline = fsum(q[d] for d in days[7:])/4
            if baseline > 0:
                ratios.append(fsum(q[d] for d in days[:7])/baseline)
    if not ratios:
        raise ValueError('no complete coin')
    return median(ratios), len(ratios)


def profile(totals, basket, rows):
    entries = [r for r in rows if r['basket'] == basket]
    first = date(2022,12,26)
    calendar = [first + timedelta(weeks=i) for i in range(206)]
    if [r['week'] for r in entries] != [d.strftime('%G-%V') for d in calendar]:
        raise ValueError('calendar mismatch')
    best = {r['week'] for r in sorted(entries, key=lambda x: (-float(x['pause7']),x['week']))[:5]}
    weekly = []
    for d, r in zip(calendar, entries):
        ratio, n = prior_ratio(totals,d)
        net = float(r['pause7'])
        group = ('top5' if r['week'] in best else 'other_win' if net > 0 else
                 'loss' if net < 0 else 'flat')
        weekly.append(dict(basket=basket, week=r['week'], coins=n, ratio=round(ratio,9),
                           signal=int(ratio > 1), group=group, pause7=net))
    summary = []
    for label in ('top5','other_win','loss','flat','all'):
        group = [r for r in weekly if label=='all' or label==r['group']]
        if not group:
            continue
        hits = [r for r in group if r['signal']]
        summary.append(dict(basket=basket, group=label, weeks=len(group), signals=len(hits),
                            fraction=round(len(hits)/len(group),6),
                            median_ratio=round(median(r['ratio'] for r in group),6),
                            net=round(fsum(r['pause7'] for r in group),2),
                            net_when_signal=round(fsum(r['pause7'] for r in hits),2)))
    return weekly, summary


if __name__ == '__main__':
    roots = list(map(Path,sys.argv[1:]))
    with (ROOT / 'm1450' / 'weekly.csv').open() as f:
        rows = list(csv.DictReader(f))
    runs = [profile(daily(roots,basket),basket,rows) for basket in ('old','new')]
    write('volume',runs[0][0]+runs[1][0])
    write('volume_summary',runs[0][1]+runs[1][1])
