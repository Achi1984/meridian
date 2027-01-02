"""Enumerate crossed levels. Exact cash flows and worst subsequent trough."""
from fractions import Fraction
from datetime import datetime, UTC


def rebuild(path):
    rows = [list(map(int, line.split(','))) for line in path.read_text().splitlines()[1:]]
    checks = {}
    for prev, now, entry, exit_ in zip(rows, rows[1:], rows[2:], rows[3:]):
        d = datetime.fromtimestamp(exit_[0], UTC).date()
        if d.year < 2024:
            continue
        levels = [x for x in range(50000, now[1]+1, 50000) if prev[1] < x]
        if levels:
            tag = 'full' if levels[-1] % 100000 == 0 else 'half'
            qty = Fraction(100000, entry[1])
            gross = qty * exit_[1] / 100
            for b in (11,33):
                rate = Fraction(b, 10000)
                checks[str(d), b] = tag, gross*(1-rate) - 1000*(1+rate)
    return checks


def stats(xs):
    equity = [0]
    for x in xs:
        equity.append(equity[-1]+x)
    dd = max(x-min(equity[i:]) for i,x in enumerate(equity))
    return len(xs), equity[-1], equity[-1]/len(xs), equity[-1]-sum(sorted(xs,reverse=True)[:3]), dd
