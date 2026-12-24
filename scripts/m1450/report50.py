"""Week-level diagnostic of the frozen pause7 portfolio, by pre-entry phase."""
from collections import defaultdict
from math import fsum, isfinite

PHASES = ('green', 'neutral', 'red')
ACCOUNTS = ('pause7', 'green7', 'avoid7')


def report(rows):
    """Precision uses all predictions, including flat weeks. Recall uses all target weeks.

    top5 counts how many of the basket's five largest pause7 weeks fall in
    the indicated phase. Select green only for green7 or green+neutral for
    avoid7. Sums reflect actual separate replays of each account.
    """
    baskets = defaultdict(dict)
    for row in rows:
        index = baskets[row['basket']]
        if row['week'] in index:
            raise ValueError('duplicate basket-week')
        if row['phase'] not in PHASES or not all(isfinite(row[k]) for k in ACCOUNTS):
            raise ValueError('invalid phase or PnL')
        index[row['week']] = row
    out = []
    for basket, index in sorted(baskets.items()):
        best = set(sorted(index, key=lambda w: (-index[w]['pause7'], w))[:5])
        for phase in PHASES:
            group = [r for r in index.values() if r['phase'] == phase]
            wins = sum(r['pause7'] > 0 for r in group)
            losses = sum(r['pause7'] < 0 for r in group)
            sign = {'green': 1, 'red': -1, 'neutral': 0}[phase]
            hits = wins if sign == 1 else losses
            targets = sum(sign*r['pause7'] > 0 for r in index.values())
            out.append(dict(
                basket=basket, phase=phase, weeks=len(group), wins=wins,
                losses=losses, flat=len(group)-wins-losses,
                top5=sum(r['week'] in best for r in group),
                precision=round(hits/len(group), 6) if sign and group else None,
                recall=round(hits/targets, 6) if targets else None,
                **{k: round(fsum(r[k] for r in group), 2) for k in ACCOUNTS}))
    return out
