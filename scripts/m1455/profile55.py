"""M14.51. Descriptive only: rank weeks by known outcome, never generate signals."""
import csv
from collections import defaultdict
from math import fsum, isfinite
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent


def number(value):
    x = float(value)
    if not isfinite(x):
        raise ValueError('nonfinite observation')
    return x


def summarize(basket, group, weeks, calendar, booked):
    """Previous week's metrics get one vote per week, entry features one per fill."""
    items = [x for week in weeks for x in booked[basket, week]]
    funded = [number(x['funding']) for x in items if x['funding'] != '']
    pnl = [number(x['net']) for x in items]
    by_coin = defaultdict(list)
    for x, net in zip(items, pnl):
        by_coin[x['coin']].append(net)
    # Largest absolute contribution, reported with its sign.
    lead = min(by_coin, key=lambda c: (-abs(fsum(by_coin[c])), c))
    return dict(basket=basket, group=group, week=weeks[0] if group=='detail' else '',
                weeks=len(weeks), trades=len(items), net=round(fsum(pnl), 2),
                median_trades=median(len(booked[basket,w]) for w in weeks),
                median_prior_btc=round(median(calendar[w][1] for w in weeks), 8),
                median_prior_breadth=round(median(calendar[w][2] for w in weeks), 6),
                median_turnover=round(median(number(x['turnover']) for x in items), 2),
                median_btc_vol=round(median(number(x['vol']) for x in items), 8),
                funding_n=len(funded), funding_coverage=round(len(funded)/len(items), 6),
                median_funding=round(median(funded), 10) if funded else None,
                best_trade=round(max(pnl), 2), worst_trade=round(min(pnl), 2),
                dominant_coin=lead, dominant_net=round(fsum(by_coin[lead]), 2))


def profile(weekly, fills):
    calendars = defaultdict(dict)
    for x in weekly:
        cal = calendars[x['basket']]
        n, p = int(x['total']), int(x['positive'])
        if x['week'] in cal or not 0 <= p <= n or n == 0:
            raise ValueError('invalid calendar')
        cal[x['week']] = (number(x['pause7']), number(x['btc']), p/n)
    booked = defaultdict(list)
    seen = set()
    for x in fills:
        b, w = x['basket'], x['week']
        key = b, x['coin'], x['t']
        if key in seen or w not in calendars.get(b, {}):
            raise ValueError('duplicate or unmatched fill')
        seen.add(key)
        booked[b,w].append(x)
    out = []
    for b, cal in sorted(calendars.items()):
        for w, (net, _, _) in cal.items():
            items = booked[b,w]
            # Allow for per-fill and weekly rounding to six decimals.
            if abs(fsum(number(x['net']) for x in items) - net) > (len(items)+1)*.00000051:
                raise ValueError(f'weekly net mismatch {b} {w}')
        ordered = sorted(cal, key=lambda w: (-cal[w][0], w))
        wins = [w for w in ordered if cal[w][0] > 0]
        if len(wins) < 5:
            raise ValueError('insufficient positive weeks')
        losses = [w for w in ordered if cal[w][0] < 0]
        groups = [('top5', wins[:5]), ('other_win', wins[5:]), ('loss', losses)]
        groups.extend(('detail', [w]) for w in wins[:5])
        for name, group in groups:
            if group:
                out.append(summarize(b, name, group, cal, booked))
    return out


if __name__ == '__main__':
    with (HERE.parent/'m1450'/'weekly.csv').open() as f, (HERE/'fills.csv').open() as g:
        rows = profile(csv.DictReader(f), csv.DictReader(g))
    with (HERE/'profile.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
