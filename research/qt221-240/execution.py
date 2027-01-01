"""QT231–240: hypothetical spot execution and offline diagnostics. No order API."""
from collections import Counter
import csv
from datetime import datetime, timezone
from heapq import heappop, heappush
from itertools import count
import json
from math import fsum, isfinite
import sys
import time

MIN = 60000
DAY = 1440 * MIN
START = int(datetime(2027, 1, 3, tzinfo=timezone.utc).timestamp()) * 1000
SPLIT = START + 30 * DAY
END = SPLIT + 60 * DAY
MARKETS = ('ALGO', 'BTC')


def _levels(rows, ask):
    book = [(float(p), float(q)) for p, q in rows]
    if any(not isfinite(x) or x <= 0 for level in book for x in level):
        raise ValueError('bad price or size')
    for (p, _), (next_price, _) in zip(book, book[1:]):
        if not (p < next_price if ask else p > next_price):
            raise ValueError('duplicate or unsorted price')
    return book


def simulate(asks, bids, fee_bp=10, notional=1000):
    """Walk asks at entry and later bids. Costs in USDT, net is a fraction."""
    if not (0 <= fee_bp < 10000 and 0 < notional < float('inf')):
        raise ValueError('fee or notional')
    fee = float(fee_bp) / 10000
    budget = float(notional)
    asks, bids = _levels(asks, True), _levels(bids, False)
    left = budget
    bought = []
    for price, size in asks:
        cost = min(left, price * size)
        bought.append(cost / price)
        left -= cost
        if left <= 0:
            break
    if left > budget * 1e-12 or not bought:
        return None
    qty = fsum(bought)
    remaining = qty
    receipts = []
    for price, size in bids:
        filled = min(remaining, size)
        receipts.append(price * filled)
        remaining -= filled
        if remaining <= 0:
            break
    if remaining > qty * 1e-12 or not receipts:
        return None
    received = fsum(receipts)
    buy, sell = budget / qty, received / qty
    fees = fee * (budget + received)
    slippage = (buy / asks[0][0] - 1) + (1 - sell / bids[0][0])
    return dict(qty=qty, buy_vwap=buy, sell_vwap=sell,
                buy_levels=len(bought), sell_levels=len(receipts),
                slippage_bp=max(0., slippage * 10000),
                fee_cost=fees, gross=received / budget - 1,
                net=(received - budget - fees) / budget)


class Kelly:
    """All valid reference outcomes, including negative and unallocated returns."""
    def __init__(self):
        self.x = []
        self.slope0 = self.slope1 = 0.

    def add(self, r):
        if not isfinite(r) or r <= -1:
            raise ValueError('invalid Kelly return')
        self.x.append(r)
        self.slope0 += r
        self.slope1 += r / (1 + r)

    def weight(self):
        n = len(self.x)
        if n < 30 or self.slope0 <= 0:
            return 0.
        limit = .25 * n / (n + 30)
        if self.slope1 >= 0:
            return limit
        lo, hi = 0., 1.
        for _ in range(45):
            f = (lo + hi) / 2
            if fsum(r / (1 + f*r) for r in self.x) > 0:
                lo = f
            else:
                hi = f
        return limit * (lo + hi) / 2


class Budget:
    """Realized equity, simultaneous settlements batched, reservations at par."""
    def __init__(self):
        self.nav = self.peak = self.opening = 1000.
        self.dd = 0.
        self.day = None
        self.open = {}
        self.daily = self.frozen = False
        self.events = Counter()

    def tick(self, stamp):
        if self.day != stamp // DAY:
            self.opening, self.daily, self.day = self.nav, False, stamp // DAY

    def settle(self, stamp, results):
        self.tick(stamp)
        self.nav += fsum(self.open.pop(symbol, 0.) * r for symbol, r in results.items())
        self.peak = max(self.nav, self.peak)
        self.dd = max(self.dd, 1 - self.nav / self.peak)
        self.daily |= self.nav <= .99 * self.opening
        self.frozen |= self.nav <= .90 * self.peak

    def reserve(self, symbol, weight):
        if not 0 <= weight <= .25:
            raise ValueError('invalid weight')
        if weight == 0:
            reason = 'zero'
        elif self.frozen:
            reason = 'drawdown'
        elif self.daily:
            reason = 'daily'
        elif symbol in self.open:
            reason = 'duplicate'
        else:
            amount = min(weight * min(1000., self.nav),
                         max(0., .25 * self.nav - fsum(self.open.values())))
            if amount > 1e-9:
                self.open[symbol] = amount
                self.events[symbol] += 1
                return amount
            reason = 'capacity'
        self.events[reason] += 1
        return 0.


def replay(rows):
    account = Budget()
    history = {s: Kelly() for s in MARKETS}
    queue, ids = [], count()

    def before(at):
        while queue and queue[0][0] < at:
            stamp = queue[0][0]
            exposures = {}
            while queue and queue[0][0] == stamp:
                _, _, returns, names = heappop(queue)
                for s in MARKETS:
                    history[s].add(returns[s])
                    if s in names:
                        exposures[s] = returns[s]
            account.settle(stamp, exposures)

    expected = START
    gaps = 0
    for row in rows:
        t = int(row['minute'])
        if t != expected or t >= END:
            raise ValueError('unordered or missing minute')
        expected += MIN
        if row['valid'] not in ('0','1'):
            raise ValueError('unknown validity')
        before(t)
        account.tick(t)
        # The split and end buffers are known ex ante, independently of returns.
        eligible = SPLIT < t < END - 2*MIN
        names = [s for s in MARKETS if eligible and account.reserve(s, history[s].weight())]
        if row['valid'] == '0':
            gaps += 1
            if names:
                return dict(status='censored_missing_outcome', minute=t)
            continue
        exit_ms = int(row['exit_ms'])
        if exit_ms < t + MIN:
            raise ValueError('premature sale')
        if t < SPLIT <= exit_ms:
            raise ValueError('fit boundary crossed')
        if exit_ms >= END:
            if names:
                return dict(status='censored_end', minute=t)
            continue
        returns = {s: float(row[s.lower() + '_net']) for s in MARKETS}
        heappush(queue, (exit_ms, next(ids), returns, names))
    if expected != END:
        raise ValueError('partial study')
    before(END)
    return dict(status='offline_diagnostic', end_usdt=account.nav, realized_dd=account.dd,
                counts=dict(account.events), gaps=gaps)


def run(path):
    if time.time_ns() // 1000000 < END:
        raise RuntimeError('locked until 2027-04-03T00:00Z')
    with open(path, newline='', encoding='utf-8') as f:
        return replay(csv.DictReader(f))


if __name__ == '__main__':
    print(json.dumps(run(sys.argv[1]), sort_keys=True, allow_nan=False))
