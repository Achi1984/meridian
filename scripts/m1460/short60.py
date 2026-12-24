"""M14.59 offline short filter per #2438. Nominal is entry notional."""
import csv
import sys
from collections import defaultdict
from datetime import date
from decimal import Decimal
from math import fsum, isclose
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'm1455'))
from run55 import Book, EARLY, LATE, data, triggers, write


def strict(bars, quotes, rates, i):
    """Previous 4 complete bars, settlement strictly before the entry open."""
    if i < 4 or fsum(quotes[i-4:i]) < 1_000_000:
        return False
    last = max((j for j in rates if j < i), default=None)
    if last is None or rates[last] is None or not rates[last] >= 0:
        return False
    hi, close = (Decimal(str(bars[i-1][k])) for k in (1, 3))
    return hi > 0 and hi - close >= Decimal('0.0084') * hi


def evaluate(roots, basket):
    books = {(rule, bp): Book('short', bp)
             for rule in ('short', 'strict') for bp in (7, 14)}
    nominal_hours = defaultdict(float)
    slots = defaultdict(float)
    calendar_hours = 0
    for month in EARLY + LATE:
        if not '2023-01' <= month <= '2026-11':
            continue
        start, bars, rates, quotes = data(roots, basket, month)
        calendar_hours += len(bars['BTC']) / 4
        orders = {'short': defaultdict(dict), 'strict': defaultdict(dict)}
        for coin, q in quotes.items():
            for i in triggers(bars[coin], q):
                orders['short'][i][coin] = -1
                if strict(bars[coin], q, rates[coin], i):
                    orders['strict'][i][coin] = -1
        for key, book in books.items():
            batch = orders[key[0]]
            for i in range(97, len(bars['BTC'])):
                if i not in batch and not book.open:
                    continue
                book.step(start, i, bars, rates, batch.get(i, {}))
                slots[key] += len(book.open) / 4
                nominal_hours[key] += sum(x[1] for x in book.open.values()) / 4
            if book.open:
                raise ValueError('open at month end')
    if calendar_hours != (date(2026,12,1) - date(2023,1,1)).days * 24:
        raise ValueError('calendar')
    with (ROOT / 'm1455' / 'results.csv').open() as f:
        control = {int(r['bp']): r for r in csv.DictReader(f)
                   if r['rule']=='short' and r['basket']==basket}
    out = []
    for key, book in books.items():
        rule, bp = key
        net = fsum(book.closed)
        if (not isclose(net, book.cash-4000, abs_tol=1e-5)
                or not isclose(net, fsum(book.weeks.values()), abs_tol=1e-5)
                or slots[key] != book.hours):
            raise ValueError('ledger')
        v = sorted(book.weeks.values())
        row = dict(basket=basket, rule=rule, bp=bp, trades=len(book.closed),
                   net=round(net, 2), dd_pct=round(book.dd_pct, 2),
                   ex5=round(fsum(v[:-5]), 2),
                   avg_nominal=round(nominal_hours[key]/calendar_hours, 2),
                   slot_hours=slots[key],
                   per1000days=round(net*24000/nominal_hours[key], 2)
                   if nominal_hours[key] else None)
        if rule == 'short' and any(row[k]!=float(control[bp][k])
                for k in ('trades','net','dd_pct','ex5')):
            raise ValueError('M14.54 drift')
        out.append(row)
    return out


if __name__ == '__main__':
    roots = list(map(Path, sys.argv[1:]))
    write('short', evaluate(roots, 'old') + evaluate(roots, 'new'))
