"""Descriptive attribution on baseline fills. Each filter partitions each sample.

The two new subperiods overlap the new aggregate. Unknowns are reported apart
from known approvals. ex5 excludes each bin's own five best UTC entry weeks,
including zero weeks in the calendar, without replacement trades.
"""
import csv
from collections import defaultdict
from datetime import datetime, timezone
from math import fsum, isfinite
from pathlib import Path

HERE = Path(__file__).resolve().parent
SAMPLES = ('old_pre2025', 'old_2025plus', 'new', 'extra', 'new_pre2025', 'new_2025plus')


def oi_group(row):
    try:
        early, late, funding = (float(row[k]) for k in ('oi65', 'oi5', 'funding'))
    except (ValueError, TypeError):
        return 'unknown'
    if not all(map(isfinite, (early, late, funding))) or min(early, late) <= 0:
        return 'unknown'
    return 'blocked' if late <= early and funding > 0 else 'allowed'


def metrics(rows, calendar_weeks):
    weeks = defaultdict(list)
    for week, net, scaled in rows:
        weeks[week].append(net)
    total = fsum(x[1] for x in rows)
    values = sorted([fsum(x) for x in weeks.values()] + [0.] * (calendar_weeks - len(weeks)))
    return dict(n=len(rows), wins=sum(x[1] > 0 for x in rows),
                big_wins=sum(x[2] >= 30 for x in rows), net=round(total, 2),
                mean_per1000=round(fsum(x[2] for x in rows)/len(rows), 4) if rows else None,
                ex5=round(fsum(values[:-5]), 2))


def profile(rows):
    bins = defaultdict(list)
    seen = set()
    for row in rows:
        b, t = row['basket'], int(row['t'])
        key = b, row['coin'], t
        if key in seen or b not in ('old', 'new', 'extra'):
            raise ValueError('duplicate fill or invalid basket')
        seen.add(key)
        if not 1672531200 <= t < 1796083200 or t % 900 or (b == 'extra' and t < 1735689600):
            raise ValueError('outside calendar')
        stamp = datetime.fromtimestamp(t, timezone.utc)
        net, amount = float(row['net']), float(row['amount'])
        if not isfinite(net) or not isfinite(amount) or amount <= 0:
            raise ValueError('invalid PnL or amount')
        obs = stamp.strftime('%G-%V'), net, 1000*net/amount
        period = b + ('_pre2025' if stamp.year < 2025 else '_2025plus')
        groups = [period] if b == 'old' else [b, period] if b == 'new' else [b]
        exhaust = {'1': 'blocked', '0': 'allowed', 'True': 'blocked',
                   'False': 'allowed', '': 'unknown'}[str(row['exhaust'])]
        for group in groups:
            bins[group, 'oi', oi_group(row)].append(obs)
            bins[group, 'exhaust', exhaust].append(obs)
    # ISO 2025-01 straddles the calendar split and counts in each subperiod.
    counts = {g: 206 if g == 'new' else 106 if g.endswith('pre2025') else 101
              for g in SAMPLES}
    return [dict(sample=g, rule=k, status=s, **metrics(bins[g,k,s], counts[g]))
            for g in SAMPLES for k in ('oi','exhaust')
            for s in ('blocked','allowed','unknown')]


if __name__ == '__main__':
    with (HERE/'entries.csv').open() as f:
        out = profile(csv.DictReader(f))
    with (HERE/'profile.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=out[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(out)
