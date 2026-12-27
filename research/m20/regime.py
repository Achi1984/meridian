"""M20.11–20. Offline USD-independent BTC labels and USDT exit diagnostics."""
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from math import isfinite, sqrt, fsum
from statistics import stdev
import csv
from pathlib import Path

END = date(2026, 11, 30)
DAY = timedelta(days=1)


def _check(d):
    if type(d) is not date or d > END:
        raise ValueError("outside historical window")


def label(history):
    """Last 200 complete BTC closes, ending D-1. Boundaries count as neutral."""
    if len(history) != 200 or not all(isfinite(x) and x > 0 for x in history):
        raise ValueError("need 200 valid closes")
    mean = fsum(history) / 200
    return 'bull' if history[-1] > mean*1.02 else 'bear' if history[-1] < mean*.98 else 'flat'


def step(weight, phase):
    target = {'bull': 1., 'flat': .50, 'bear': .25}[phase]
    if weight not in (.25, .50, .75, 1.):
        raise ValueError("weight")
    return min(weight + .25, max(weight - .25, target))


def signals(btc, start, end, factors=None):
    """D-close is known from D+1 UTC. Factors keyed by observation day.

    Each optional observation = (UTC availability datetime, breadth fraction,
    BTC dominance fraction, SPY and QQQ close-to-close fractional returns).
    No stale carries or substitutions. Diagnostics do not change the risk rule.
    """
    _check(start)
    _check(end)
    if start > end:
        raise ValueError("empty")
    for d in btc:
        _check(d)
    for d in factors or {}:
        _check(d)
    weight, result, d = 1., {}, start
    while d <= end:
        try:
            h = [btc[d - DAY*i] for i in range(200, 0, -1)]
        except KeyError as exc:
            raise ValueError("BTC calendar gap") from exc
        phase = label(h)
        weight = step(weight, phase)
        sigma = stdev([y/x-1 for x, y in zip(h[-64:], h[-63:])])*sqrt(365)
        aux = (factors or {}).get(d-DAY)
        breadth = dominance = equities = None
        if aux is not None:
            available, b, dom, spy, qqq = aux
            if available.tzinfo is None or available.astimezone(timezone.utc).date() > END:
                raise ValueError("availability")
            if available < datetime(d.year, d.month, d.day, tzinfo=timezone.utc):
                if not (0 <= b <= 1 and 0 <= dom <= 1 and isfinite(spy) and isfinite(qqq)):
                    raise ValueError("factors")
                breadth, dominance, equities = b, dom, spy < 0 and qqq < 0
        result[d] = dict(phase=phase, weight=weight, vol_cap=.10/sigma if sigma > .10 else 1.,
                         breadth=breadth, dominance=dominance, both_down=equities)
        d += DAY
    return result


def group(rows, labels=None):
    """Ex-post attribution only. Exit dates cannot substitute for entry dates."""
    books = defaultdict(list)
    for row in rows:
        d = datetime.fromtimestamp(int(row['exit_ms']) / 1000, timezone.utc).date()
        _check(d)
        if row['base'] not in ('183', 'algo'):
            continue
        pnl = Decimal(row['pnl'])
        if not pnl.is_finite():
            raise ValueError("pnl")
        phase = 'unknown' if labels is None else labels[d]['phase']
        books[row['base'], phase].append((d, pnl))
    for (book, phase), trades in sorted(books.items()):
        weeks = defaultdict(Decimal)
        for d, p in trades:
            weeks[d.isocalendar()[:2]] += p
        values = [p for d, p in trades]
        total = sum(values)
        if abs(fsum(map(float, values))-float(total)) > 1e-7:
            raise ArithmeticError("float and decimal totals disagree")
        yield (book, phase, len(values), total, total-sum(sorted(values)[-5:]),
               total-sum(sorted(weeks.values())[-5:]))


if __name__ == '__main__':
    import sys
    out = csv.writer(sys.stdout, lineterminator='\n')
    out.writerow(['source', 'strategy', 'phase', 'exits', 'net', 'ex5trades', 'ex5weeks'])
    for era in ('early', 'OKX'):
        for bp in (7, 14):
            path = Path(sys.argv[1]) / f'flows_{era}_{bp}_215.csv'
            with path.open() as stream:
                for rec in group(csv.DictReader(stream)):
                    out.writerow([path.name, *rec])
