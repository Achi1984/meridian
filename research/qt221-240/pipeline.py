"""Receive-time sampling. Only past observations enter a decision."""
from math import isfinite
from execution import MIN, START, SPLIT, END, simulate
from feed import PAIRS

WAIT = 5000
NAMES = ('algo', 'btc')
FIELDS = ['minute', 'valid', 'exit_ms', 'reason'] + [
    s+'_'+k for s in NAMES for k in
    ('ofi','depth','flow','updates','lag_ms','entry_ms','exit_ms',
     'buy_vwap','sell_vwap','slippage_bp','net','stress')]


def change(old, new):
    b, q, a, r = old
    B, Q, A, R = new
    return (Q if B >= b else 0) - (q if B <= b else 0) - (
        R if A <= a else 0) + (r if A >= a else 0)


class Book:
    def __init__(self):
        self.bids, self.asks = {}, {}
        self.seq = self.top = None
        self.ts = self.last = self.lag = 0
        self.clear()

    def clear(self):
        self.ofi = self.depth = self.flow = self.n = 0

    def feature(self, t):
        if not self.n or t-self.last > WAIT:
            return None
        depth = self.depth/self.n
        return dict(ofi=self.ofi/depth, depth=depth, flow=self.flow,
                    updates=self.n, lag_ms=max(1, self.lag))

    def apply(self, t, action, d):
        ts, prev, seq = int(d['ts']), int(d['prevSeqId']), int(d['seqId'])
        if not 0 <= t-ts <= WAIT or ts < self.ts:
            raise ValueError('clock')
        if self.seq is None:
            if action != 'snapshot' or prev != -1:
                raise ValueError('snapshot')
        elif action != 'update' or prev != self.seq or t-self.last > WAIT:
            raise ValueError('gap')
        elif seq == prev:
            if d['bids'] or d['asks']:
                raise ValueError('duplicate')
            return False
        for key, side in [('bids', self.bids), ('asks', self.asks)]:
            for p, q, *_ in d[key]:
                p, q = float(p), float(q)
                if not (isfinite(p) and p > 0 and isfinite(q) and q >= 0):
                    raise ValueError('level')
                if q:
                    side[p] = q
                else:
                    side.pop(p, None)
            if len(side) > 400:
                for p in sorted(side, reverse=key=='bids')[400:]:
                    del side[p]
        b, a = max(self.bids), min(self.asks)
        if b >= a:
            raise ValueError('cross')
        top = (b, self.bids[b], a, self.asks[a])
        if self.top:
            self.ofi += change(self.top, top)
            self.depth += (top[1]+top[3])/2
            self.n += 1
        self.seq, self.ts, self.last, self.lag, self.top = seq, ts, t, t-ts, top
        return True


class Engine:
    def __init__(self, first, save):
        self.save = save
        self.books = {p:Book() for p in PAIRS}
        self.ids = {p:set() for p in PAIRS}
        self.t = first // MIN * MIN
        self.last = first
        self.ready = False
        self.pending = {}

    def tick(self, t):
        if t < self.last:
            raise ValueError('receive clock')
        self.last = t
        while t >= self.t+MIN:
            self.t += MIN
            f = [b.feature(self.t) for b in self.books.values()]
            if self.ready and all(f) and self.t not in (START, SPLIT, END):
                row = dict(minute=self.t, valid=0, reason='timeout')
                for name, feat in zip(NAMES, f):
                    row.update({name+'_'+k:v for k,v in feat.items()})
                self.pending[self.t] = (row, {})
            for b in self.books.values():
                b.clear()
            for ids in self.ids.values():
                ids.clear()
            self.ready = all(b.top and self.t-b.last <= WAIT for b in self.books.values())
        for m in list(self.pending):
            if t > m+MIN+2*WAIT or m < SPLIT <= t or m < END <= t:
                row, _ = self.pending.pop(m)
                self.save(row)

    def push(self, t, e):
        self.tick(t)
        pair = e['arg']['instId']
        b = self.books[pair]
        name = pair.split('-')[0].lower()+'_'
        for d in e['data']:
            if e['arg']['channel'] == 'trades':
                key = d['tradeId']
                if key not in self.ids[pair] and self.t <= int(d['ts']) <= t:
                    self.ids[pair].add(key)
                    b.flow += float(d['sz']) * {'buy':1,'sell':-1}[d['side']]
                continue
            if e['arg']['channel'] != 'books':
                raise ValueError('channel')
            if not b.apply(t, e['action'], d):
                continue
            for m, (row, entries) in list(self.pending.items()):
                if name+'exit_ms' in row:
                    continue
                if pair not in entries:
                    if m+row[name+'lag_ms'] <= b.ts <= t <= m+WAIT:
                        entries[pair] = sorted(b.asks.items())
                        row[name+'entry_ms'] = t
                    continue
                due = row[name+'entry_ms']+MIN
                if not due <= b.ts <= t <= due+WAIT:
                    continue
                bids = sorted(b.bids.items(), reverse=True)
                fill = simulate(entries[pair], bids)
                if fill is None:
                    row['reason'] = 'depth'
                    del self.pending[m]
                    self.save(row)
                    continue
                row[name+'exit_ms'] = t
                for k in ('buy_vwap','sell_vwap','net','slippage_bp'):
                    row[name+k] = fill[k]
                row[name+'stress'] = simulate(entries[pair], bids, 20)['net']
                if all(n+'_exit_ms' in row for n in NAMES):
                    row.update(exit_ms=t, valid=1, reason='ok')
                    del self.pending[m]
                    self.save(row)
