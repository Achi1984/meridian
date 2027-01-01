"""One isolated synthetic snapshot. No exchange adapter, credentials or live mode."""
from dataclasses import dataclass
from decimal import Decimal as D
from threading import RLock


@dataclass(frozen=True)
class Request:
    symbol: str
    side: int
    bar: int
    entry: float
    stop: float
    spread: float
    step: float
    cost: float = .0016
    leverage: float = 1
    lane: str = 'trend'
    factor: float = 1
    healthy: bool = False


class Desk:
    def __init__(self, equity=5000, peak=5000, day=0, week=0, age=0, errors=0):
        self.equity, self.peak, self.day, self.week, self.age, self.errors = map(
            lambda x: D(str(x)), (equity, peak, day, week, age, errors))
        self.lock = RLock()
        self.orders = {}
        self.paused = False
        self.log = []

    def submit(self, r):
        with self.lock:
            try:
                result = self._check(r)
            except (ArithmeticError, ValueError, TypeError, AttributeError):
                result = 'invalid'
            self.log.append((r, result))
            return result

    def _check(self, r):
        e = self.equity
        a, b, spread, step, cost, lev, factor = map(
            lambda x: D(str(x)), (r.entry, r.stop, r.spread, r.step,
                                  r.cost, r.leverage, r.factor))
        if not all(x.is_finite() for x in (a, b, spread, step, cost, lev, factor,
                   e, self.peak, self.day, self.week, self.age, self.errors)):
            return 'invalid'
        if (self.paused or r.healthy is not True or not 0 <= self.age <= 90
                or not 0 <= self.errors < 3):
            return 'paused'
        if not 0 < e <= self.peak or e <= self.peak * D('.90'):
            return 'drawdown'
        if self.day <= -e * D('.02') or self.week <= -e * D('.05'):
            return 'loss limit'
        if (type(r.side) is not int or r.side not in (-1, 1)
                or type(r.bar) is not int or r.bar < 0
                or not isinstance(r.symbol, str) or not r.symbol.isalnum()
                or not r.symbol.isascii() or r.symbol != r.symbol.upper()
                or r.lane not in ('trend', 'flush')):
            return 'identity'
        key = (r.lane, r.symbol, r.side, r.bar)
        if key in self.orders:
            return 'duplicate'
        active = [o for o in self.orders.values() if o['state'] != 'closed']
        if any(o['symbol'] == r.symbol for o in active):
            return 'occupied'
        distance = (a - b) * r.side
        if min(a, b, step, distance) <= 0 or not 1 <= lev <= 3 or not 0 < factor <= 1:
            return 'size'
        if not 0 <= spread < D('.0005') or cost < D('.0016') or a*cost >= distance/10:
            return 'cost'
        same = sum(o['side'] == r.side for o in active)
        if same >= 3:
            return 'crowded'
        unit = distance + a*cost
        budget = e * D('.005') * factor * (D('.5') if same == 2 else 1)
        qty = (min(budget/unit, e/a) // step) * step
        if qty <= 0 or qty*unit > budget:
            return 'size'
        if sum(o['risk'] for o in active) + qty*unit > e*D('.015'):
            return 'risk'
        if sum(o['margin'] for o in active) + qty*a/lev > e:
            return 'margin'
        self.orders[key] = dict(symbol=r.symbol, side=r.side, qty=qty,
                                risk=qty*unit, margin=qty*a/lev, stop=b,
                                state='sent', filled=D(0), since=None)
        return 'OK'

    def event(self, key, now, filled=None, protected=False, closed=False):
        """Cumulative simulated fill. Keep full reservation until verified flat."""
        with self.lock:
            if key not in self.orders:
                self.paused = True
                self.log.append((key, now, 'unknown_position'))
                return 'unknown_position'
            o = self.orders[key]
            if o['state'] == 'closed':
                return 'closed'
            if type(now) is not int or now < o.get('last', 0):
                self.paused = True
                raise ValueError('clock')
            o['last'] = now
            if closed is True:
                o.update(state='closed', since=None)
            elif filled is None:
                self.paused = True
                o['state'] = 'unknown'
            else:
                try:
                    q = D(str(filled))
                except ArithmeticError as exc:
                    self.paused = True
                    raise ValueError('fill') from exc
                if not q.is_finite() or not o['filled'] <= q <= o['qty']:
                    self.paused = True
                    raise ValueError('fill')
                o['filled'] = q
                if q and protected is True:
                    o.update(state='protected', since=None)
                elif q:
                    self.paused = True
                    if o['since'] is None:
                        o['since'] = now
                    o['state'] = 'unprotected'
            if o['since'] is not None and now - o['since'] >= 5:
                o['state'] = 'close_required'
            self.log.append((key, now, o['state']))
            return o['state']
