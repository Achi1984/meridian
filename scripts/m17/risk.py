"""M17.05: deterministic single-writer paper model. No exchange or order API.

One Gate per shared paper account. The caller supplies verified winner versions,
correlation groups, cumulative protective coverage and marked account snapshots.
A halted gate needs human reconciliation. It never simulates a successful flatten.
"""
import json
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from decimal import Decimal
from math import isfinite
from pathlib import Path


@dataclass(frozen=True)
class Ticket:
    key: str
    strategy: str
    symbol: str
    group: str
    side: str
    qty: float
    price: float
    stop: float
    costs: float  # positive round-trip costs plus slippage allowance in USDT


@dataclass(frozen=True)
class Snapshot:
    now: datetime
    feed: datetime
    equity: float
    opening: float
    peak: float


def valid(x):
    return type(x) in (float, int) and 0 < x <= 1e15 and isfinite(x)


def number(x):
    return Decimal(str(x))


def risk(t):
    return number(t.qty) * abs(number(t.price) - number(t.stop)) + number(t.costs)


def notional(t):
    return number(t.qty) * number(t.price)


def utc(t):
    return (isinstance(t, datetime) and t.tzinfo == timezone.utc and
            t < datetime(2026, 12, 31, 23, tzinfo=timezone.utc))


def label(s):
    return isinstance(s, str) and s and s.strip() == s


class Gate:
    def __init__(self, winners, kill_file):
        if isinstance(winners, str):
            raise ValueError('explicit winner list required')
        self.winners = frozenset(winners)
        if not all(map(label, self.winners)):
            raise ValueError('invalid winner')
        self.kill_file = Path(kill_file)
        self.active = {}
        self.filled = {}
        self.used = set()
        self.halt = None
        self.last = None
        self.log = []

    def _record(self, key, reason, latch=False):
        if latch and not self.halt:
            self.halt = reason
        self.log.append((key if label(key) else None, reason))
        return reason

    def observe(self, s):
        """Check even when no new signal arrives. Return None only when safe."""
        if self.halt:
            return self.halt
        try:
            self.kill_file.lstat()
        except FileNotFoundError:
            pass
        except OSError:
            return self._record(None, 'kill_unreadable', True)
        else:
            return self._record(None, 'kill', True)
        if not isinstance(s, Snapshot) or not utc(s.now) or not utc(s.feed):
            return self._record(None, 'time', True)
        if not 0 <= (s.now - s.feed).total_seconds() < 60:
            return self._record(None, 'stale', True)
        if not all(valid(x) for x in (s.equity, s.opening, s.peak)) or s.peak < max(s.opening, s.equity):
            return self._record(None, 'account', True)
        old = self.last
        if old and (s.now < old.now or s.feed < old.feed or s.peak < old.peak or
                    (s.now.date() == old.now.date() and s.opening != old.opening)):
            return self._record(None, 'regression', True)
        self.last = s
        if number(s.equity)*100 <= number(s.peak)*85:
            return self._record(None, 'drawdown', True)
        if number(s.equity)*100 <= number(s.opening)*97:
            return self._record(None, 'daily', True)
        return None

    def reserve(self, t, s):
        reason = self.observe(s)
        key = getattr(t, 'key', None)
        if reason:
            return self._record(key, reason)
        if not isinstance(t, Ticket) or not all(map(label, (key, t.strategy, t.symbol, t.group))):
            return self._record(key, 'identity')
        if key in self.used:
            return self._record(key, 'duplicate')
        if t.strategy not in self.winners:
            return self._record(key, 'unverified')
        if not all(valid(x) for x in (t.qty, t.price, t.stop, t.costs)):
            return self._record(key, 'invalid')
        if not ((t.side == 'long' and t.stop < t.price) or (t.side == 'short' and t.stop > t.price)):
            return self._record(key, 'stop')
        book = [*self.active.values(), t]
        budget = number(s.equity)/200
        if len(book) > 3:
            return self._record(key, 'slots')
        if sum(map(notional, book)) > number(s.equity):
            return self._record(key, 'gross')
        if sum(map(risk, book)) > budget*3:
            return self._record(key, 'total')
        groups = {}
        symbols = {}
        for item in book:
            if symbols.setdefault(item.symbol, item.group) != item.group:
                return self._record(key, 'group_conflict')
            groups[item.group] = groups.get(item.group, 0) + risk(item)
        if max(groups.values()) > budget:
            return self._record(key, 'group')
        self.active[key] = t
        self.used.add(key)
        self.filled[key] = 0
        return self._record(key, 'reserved')

    def timeout(self, key):
        return self._record(key, 'unknown', True)

    def fill(self, key, cumulative, protected):
        """Retain the entire reservation through partial fills."""
        if not label(key) or key not in self.active or not valid(cumulative) or not (
                self.filled[key] <= cumulative <= self.active[key].qty):
            return self._record(key, 'inconsistent', True)
        self.filled[key] = cumulative
        if not valid(protected) or protected != cumulative:
            return self._record(key, 'unprotected', True)
        return self._record(key, 'covered')

    def close(self, key, *, confirmed_flat):
        if not label(key) or key not in self.active or confirmed_flat is not True:
            return self._record(key, 'unknown', True)
        del self.active[key], self.filled[key]
        return self._record(key, 'closed')

    def dump(self):
        return json.dumps(dict(version=1, active=[asdict(t) for t in self.active.values()],
                               filled=self.filled, used=sorted(self.used), halt=self.halt,
                               last=asdict(self.last) if self.last else None, log=self.log),
                          default=datetime.isoformat, allow_nan=False, sort_keys=True)

    @classmethod
    def restore(cls, raw, winners, kill_file):
        """Trusted local snapshot only. Never fall back to an empty book on error."""
        data = json.loads(raw)
        gate = cls(winners, kill_file)
        if data['version'] != 1:
            raise ValueError('version')
        if data['last']:
            last = data['last']
            for name in ('now', 'feed'):
                last[name] = datetime.fromisoformat(last[name])
            gate.last = Snapshot(**last)
        gate.used = set(data['used'])
        gate.log = [tuple(event) for event in data['log']]
        gate.halt = data['halt']
        gate.filled = data['filled']
        gate.active = {item['key']: Ticket(**item) for item in data['active']}
        reserved = [k for k, action in gate.log if action == 'reserved']
        closed = {k for k, action in gate.log if action == 'closed'}
        if (len(reserved) != len(gate.used) or set(reserved) != gate.used or
                gate.used - closed != gate.active.keys() or gate.active.keys() != gate.filled.keys()
                or len(gate.active) != len(data['active']) or (gate.used and not gate.last)):
            raise ValueError('inconsistent snapshot')
        for k, t in gate.active.items():
            qty = gate.filled[k]
            if (not all(map(label, (k, t.strategy, t.symbol, t.group)))
                    or not all(map(valid, (t.qty, t.price, t.stop, t.costs)))
                    or not ((t.side == 'long' and t.stop < t.price)
                            or (t.side == 'short' and t.stop > t.price))
                    or type(qty) not in (int, float) or not 0 <= qty <= t.qty):
                raise ValueError('invalid reservation')
        if any(t.strategy not in gate.winners for t in gate.active.values()):
            gate._record(None, 'removed_winner', True)
        return gate
