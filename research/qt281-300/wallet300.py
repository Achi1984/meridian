"""QT281–297 · isolated counterfactual accounts, no order interface."""
from collections import Counter
import csv
from datetime import date
from math import fsum, isfinite
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'qt261-280'))
from wallet import weight, CAP, START, write

ARMS = ('hold', 'confirmed', 'trail')
COSTS = (11, 22)


def parse_day(row):
    d = date.fromisoformat(row['date'])
    if (str(d) != row['date'] or not date(2024, 1, 1) <= d <= date(2026, 11, 27)
            or (d.year == 2025 and d > date(2025, 12, 28))):
        raise ValueError('date outside signal window')
    return d


def align(events, portfolios):
    schedule = {}
    observed = {}
    flags = {}
    for row in events:
        d = parse_day(row)
        if d.year == 2024:
            continue
        side = int(row['side'])
        if d in schedule or side not in (-1, 1) or not row['reason'].strip():
            raise ValueError('invalid event or duplicate')
        schedule[d] = side
        if row['reason'] == 'observed':
            observed[d] = {}
            flags[d] = float(row['confirmed'])
    days = sorted(schedule)
    if any((b-a).days < 4 for a,b in zip(days,days[1:])):
        raise ValueError('overlap or cooldown')
    if {d.year for d in observed} != {2025, 2026}:
        raise ValueError('need both history and test events')
    for row in portfolios:
        d = parse_day(row)
        if d.year == 2024:
            continue
        bp, side = int(row['bp']), int(row['side'])
        flag = float(row['confirmed'])
        if (d not in observed or side != schedule[d] or bp not in COSTS
                or bp in observed[d] or flag not in (0, 1)
                or flags[d] != flag):
            raise ValueError('duplicate or inconsistent portfolio')
        values = {k:float(row[k]) for k in ('hold','trail')}
        if any(not isfinite(x) or x < -1 for x in values.values()):
            raise ValueError('invalid margin return')
        observed[d][bp] = values
    if any(set(grid) != set(COSTS) for grid in observed.values()):
        raise ValueError('missing portfolio')
    return [(d, schedule[d], int(flags[d]), observed[d]) for d in sorted(observed)]


def control(rows, fraction):
    equity = peak = START
    worst = 0.
    for row in rows:
        if row['reason'] == 'filter':
            continue
        equity *= 1 + fraction * row['margin_return']
        peak = max(peak, equity)
        worst = max(worst, 1 - equity/peak)
    return equity, 100*worst


def account(samples, arm, bp):
    if arm not in ARMS or bp not in COSTS:
        raise ValueError('unknown scenario')
    history, rows = [], []
    equity = peak = START
    worst = 0.
    for day, side, confirmed, grid in samples:
        eligible = arm != 'confirmed' or confirmed == 1
        if day.year == 2026:
            w = weight(history) if eligible else 0.
            if not 0 <= w <= CAP:
                raise ValueError('risk limit')
            reason = ('filter' if not eligible else 'warmup' if len(history)<30
                      else 'take' if w else 'no_edge')
        # Signal and size are fixed before consuming this event's return.
        r = grid[bp]['trail' if arm == 'trail' else 'hold']
        if day.year == 2026:
            margin = equity*w
            gain = margin*r
            alt = equity*CAP*r
            equity += gain
            peak = max(peak,equity)
            worst = max(worst,1-equity/peak)
            rows.append(dict(arm=arm,bp=bp,date=day,side=side,confirmed=confirmed,
                             n_prior=len(history),reason=reason,weight=w,margin=margin,
                             notional=3*margin,margin_return=r,pnl=gain,
                             if_one_pct=alt,equity=equity))
        if eligible:
            history.append(r)
    counts = Counter(row['reason'] for row in rows)
    eligible_n = len(rows)-counts['filter']
    avg = fsum(x['weight'] for x in rows)/eligible_n if eligible_n else 0.
    result = dict(arm=arm,bp=bp,n=len(rows),eligible=eligible_n,used=counts['take'],
                  filtered=counts['filter'],warmup=counts['warmup'],no_edge=counts['no_edge'],
                  end_usdt=equity,dd_pct=100*worst,mean_eligible_weight=avg)
    for tag, rate in [('fixed',CAP),('matched',avg)]:
        result[tag+'_usdt'],result[tag+'_dd_pct'] = control(rows,rate)
    for tag, s in [('long',1),('short',-1)]:
        result[tag+'_pnl'] = fsum(x['pnl'] for x in rows if x['side']==s)
    for tag, reasons in [('filter_',('filter',)),('kelly_',('warmup','no_edge'))]:
        changes = [r['if_one_pct'] for r in rows if r['reason'] in reasons]
        result[tag+'missed_usdt'] = fsum(max(v,0.) for v in changes)
        result[tag+'avoided_usdt'] = fsum(max(-v,0.) for v in changes)
    return result,rows


def run(folder='../btc81-90'):
    root = Path(folder)
    with (root/'events90.csv').open(newline='') as e, (root/'portfolios.csv').open(newline='') as p:
        data = align(csv.DictReader(e),csv.DictReader(p))
    summary, tape = [], []
    for bp in COSTS:
        for arm in ARMS:
            row, decisions = account(data,arm,bp)
            summary.append(row)
            tape.extend(decisions)
    write('summary.csv',summary)
    write('tape.csv',tape)


if __name__ == '__main__':
    run(*sys.argv[1:])
