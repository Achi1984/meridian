"""Cross-check decisions, executions and settlement from three independent implementations."""
import csv
import math
import sys
from pathlib import Path
from collections import defaultdict
from decimal import Decimal
import engine, replay, features126, claude131, copilot134


def read(path):
    with path.open() as f:
        yield from csv.DictReader(f)


def ident(r):
    return r['era'], int(r['bp']), r['symbol'], int(r['entry'])


def check(root, terms, out):
    paths = {ident(r): r for r in read(out/'paths.csv')}
    labels = {ident(r): r for r in read(out/'first_detail.csv')}
    if paths.keys() != labels.keys() or len(paths) != 644:
        raise ValueError('population')
    lookup = features126.build(root)
    seen = set()
    count = 0
    for era, bp, _, longs, _ in engine.inputs(terms):
        for row in longs:
            key = era, bp, row[-1], row[0]
            if key not in paths:
                continue
            r = paths[key]
            if any(r[k] != labels[key][k] for k in ('activation','continuation')):
                raise ValueError(key)
            marks = replay.path_returns(root, era, bp, row)
            values = []
            for t, net in marks:
                f = lookup(row[-1], t)
                values.append((Decimal(str(net)), f[3], f[1], f[4]) if f else
                              (Decimal(str(net)), None, None, None))
            if marks[claude131.exit_index(values)] != (int(r['sold']), float(r['new'])):
                raise ValueError(('Claude',key))
            seen.add(key)
        for base in ('fixed','defensive'):
            stem = f'{base}_{era}_{bp}_'
            expected = {ident(x) for x in read(out/(stem+'hold.csv')) if x['sleeve']=='long'}
            for mode, fraction in [('dynamic',1),('half',.5)]:
                groups = defaultdict(list)
                for x in read(out/(stem+mode+'.csv')):
                    if x['sleeve']=='long':
                        groups[ident(x)].append(x)
                if groups.keys() != expected:
                    raise ValueError('entries')
                for k, sales in groups.items():
                    r = paths[k]
                    size = sum(float(x['size']) for x in sales)
                    pnl = copilot134.pnl(size,float(r['new']),float(r['original']),fraction)
                    times = {r['sold'],r['end']} if fraction == .5 else {r['sold']}
                    if sorted(times) != sorted(x['exit'] for x in sales) or not math.isclose(
                            pnl,sum(float(x['pnl']) for x in sales),abs_tol=1e-8,rel_tol=0):
                        raise ValueError(('settlement',k))
                    count += 1
    if seen != paths.keys() or count != 1724:
        raise ValueError((len(seen),count))
    print(len(seen),'paths and',count,'settlements verified')


if __name__ == '__main__':
    check(*map(Path,sys.argv[1:]))
