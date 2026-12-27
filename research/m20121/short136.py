"""M20.136–140. Compare fixed initial allocations on one synchronized UTC grid."""
import csv
from collections import defaultdict
from datetime import datetime, timezone
from hashlib import sha256
from io import StringIO
from math import isclose
from pathlib import Path
import sys

import risk51

PINS = {
    ('early',7): 'be1dbcb9e85c24faf893116b7eb2d1d06221095ff6e43cb026d867412e2e4c97',
    ('early',14): '499688b9c158d310c9e9231a076ff780a435490b4e3c1df34b05cab5e9a24a39',
    ('OKX',7): '3a5dfb1ed0e3282e5be7affab7cbf505e20b23acab4ff4843d6e6535dd847f95',
    ('OKX',14): 'f0bf4d563647ca73337619309d13fc6c56208878a271aba2303089e8e80154de',
}


class Book:
    def __init__(self):
        self.delta = defaultdict(float)
        self.sales = defaultdict(float)
        self.missing = set()
        self.fees = self.carry = 0.
        self.count = 0

    def add(self, root, era, bp, a, b, coin, size, expected, short=False):
        prices, rates = risk51.path(root, era, coin, a, b)
        prev = 0.
        for t, net, fee, funding in risk51.mark(prices, rates, a, b, size, bp, self.missing):
            if short:
                net = -net - 2*fee
                funding = -funding
            self.delta[t] += net-prev
            prev = net
        if not isclose(net, expected, abs_tol=1e-6):
            raise ValueError(('exit mismatch', era, bp, a, b, coin, net, expected))
        self.sales[b] += net
        self.fees += fee
        self.carry += funding
        self.count += 1
        return net


def defensive(root, directory, era, bp):
    raw = (directory/f'defensive_{era}_{bp}.csv').read_bytes()
    if sha256(raw).hexdigest() != PINS[era,bp]:
        raise ValueError('defensive reference changed')
    book = Book()
    for r in csv.DictReader(StringIO(raw.decode())):
        if (r['era'], int(r['bp'])) != (era,bp):
            raise ValueError('wrong case')
        book.add(root, era, bp, int(r['entry']), int(r['exit']), r['symbol'],
                 float(r['size']), float(r['pnl']))
    return book


def isolated(root, era, bp, signals):
    start, stop = risk51.WINDOWS[era]
    book = Book()
    cash = 200.
    free = start
    for a,b,r7,r14,coin in signals:
        if a < start or b >= stop:
            continue
        if a < free or b-a != risk51.DAY:
            raise ValueError('invalid short interval')
        size = min(cash,200.)/(1+bp/10000)
        cash += book.add(root, era, bp, a,b,coin,size,size*(r7 if bp==7 else r14),True)
        free = b
    return book


def metrics(long, weight, short):
    weekly = defaultdict(float)
    equity = closed = 1000.
    marked, realized = [], []
    missing = long.missing | short.missing
    for t in sorted(long.delta.keys() | short.delta.keys()):
        equity += weight*long.delta.get(t,0)+short.delta.get(t,0)
        if t % risk51.Q == 0 and t not in missing:
            marked.append(equity)
        if t in long.sales or t in short.sales:
            net = weight*long.sales.get(t,0)+short.sales.get(t,0)
            closed += net
            realized.append(closed)
            weekly[datetime.fromtimestamp(t/1000,timezone.utc).isocalendar()[:2]] += net
    if not isclose(equity, closed, abs_tol=1e-6):
        raise ValueError('terminal equity')
    removed = sum(sorted(v for v in weekly.values() if v>0)[-5:])
    return [short.count, len(missing), sum(short.sales.values()), closed-1000,
            closed-1000-removed, risk51.dd(marked), risk51.dd(realized),
            weight*long.fees+short.fees, weight*long.carry+short.carry]


def run(root, directory, out):
    import phases185
    import short195
    writer = csv.writer(out, lineterminator='\n')
    writer.writerow('era bp allocation short_trades missing_marks short_net net ex5 dd_pct closed_dd_pct fees funding'.split())
    slow,_ = phases185.build(root)
    for era in ('early','OKX'):
        signals,_ = short195.signals(root,slow,era)
        for bp in (7,14):
            long = defensive(root,directory,era,bp)
            short = isolated(root,era,bp,signals)
            for label,w,s in [('defensive',1.,Book()),('cash',.8,Book()),('short',.8,short)]:
                writer.writerow([era,bp,label,*[round(x,7) for x in metrics(long,w,s)]])


if __name__ == '__main__':
    run(Path(sys.argv[1]),Path(sys.argv[2]),sys.stdout)
