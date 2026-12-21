"""V12.169. Deterministic paper-only stop model and isolated failure drills.

The guard models a single instrument, one order at a time. Drills simulate a
serialized checkpoint, not a durable broker connection. No I/O or live keys.
"""
from datetime import datetime, timedelta, timezone
from math import isfinite
import json


def _positive(x):
    return type(x) in (float, int) and isfinite(x) and x > 0


def exit_fill(side, stop, bar):
    """Return raw stop-market price before costs, respecting adverse open gaps."""
    if type(side) not in (int, float) or side not in (1, -1):
        raise ValueError('invalid side')
    o, low, high = bar['open'], bar['low'], bar['high']
    if not all(map(_positive, (o, low, high, stop))) or not low <= o <= high:
        raise ValueError('invalid stop or price range')
    if side == 1 and low <= stop:
        return float(min(o, stop))
    if side == -1 and high >= stop:
        return float(max(o, stop))
    return None


def _utc(t):
    return isinstance(t, datetime) and t.utcoffset() == timedelta(0)


class PaperGuard:
    """Track confirmed size only. Uncertain exposure blocks further entries."""

    def __init__(self):
        self.seen = []
        self.pending = None
        self.quantity = 0.
        self.halt = None

    def request(self, key, now, feed, side, price, stop, size):
        if self.halt:
            return 'halt'
        if not isinstance(key, str) or not key.strip():
            return 'invalid'
        if key in self.seen:
            return 'duplicate'
        if self.pending or self.quantity:
            return 'busy'
        if not _utc(now) or not _utc(feed):
            return 'timezone'
        if not 0 <= (now-feed).total_seconds() < 60:
            return 'feed'
        if (type(side) is not int or side not in (-1, 1)
                or not all(map(_positive, (price, stop, size)))
                or side*(price-stop) <= 0):
            return 'invalid'
        self.seen.append(key)
        self.pending = dict(key=key, side=side, stop=stop, size=size)
        return 'reserved'

    def reply(self, key, filled):
        if self.halt or self.quantity or not self.pending or self.pending['key'] != key:
            raise ValueError('unexpected acknowledgement')
        if filled is None:
            self.halt = 'timeout'
        elif not _positive(filled) or filled > self.pending['size']:
            self.halt = 'unreconciled'
        else:
            self.quantity = filled
            if filled < self.pending['size']:
                self.halt = 'partial'
        return self.halt or 'filled'

    def check_stop(self, bar, acknowledged):
        if not self.pending or not self.quantity:
            raise ValueError('no confirmed position')
        raw = exit_fill(self.pending['side'], self.pending['stop'], bar)
        if raw is not None:
            if acknowledged is not True:
                self.halt = 'missed'
                return None
            self.quantity = 0.
            self.pending = None
        return raw


def drills():
    """Each result requires the expected behavior and checks guard state."""
    now = datetime(2026, 12, 1, tzinfo=timezone.utc)
    def enter(g, key='a', feed=now):
        return g.request(key, now, feed, 1, 100., 98., 2.)

    out = {}
    gap = dict(open=80., low=65., high=82.)
    g = PaperGuard()
    enter(g)
    g.reply('a', 2.)
    out['Blitzcrash'] = g.check_stop(gap, True) == 80. and g.quantity == 0.
    restored = PaperGuard()
    restored.__dict__.update(json.loads(json.dumps(vars(g))))
    out['Doppelauftrag nach Neustart'] = (enter(restored) == 'duplicate'
                                            and restored.pending is None)
    g = PaperGuard()
    out['Veralteter Kurs'] = enter(g, feed=now-timedelta(seconds=60)) == 'feed' and not g.seen
    wrong = now.astimezone(timezone(timedelta(hours=1)))
    out['Falsche Zeitzone'] = enter(g, feed=wrong) == 'timezone' and not g.seen
    enter(g)
    g.reply('a', 2.)
    out['Stopp verpasst'] = (g.check_stop(gap, False) is None and g.halt == 'missed'
                             and g.quantity == 2. and enter(g, 'b') == 'halt')
    g = PaperGuard()
    enter(g)
    out['API-Zeitüberschreitung'] = (g.reply('a', None) == 'timeout' and g.pending is not None
                                    and enter(g, 'b') == 'halt')
    g = PaperGuard()
    enter(g)
    out['Teilausführung'] = (g.reply('a', .75) == 'partial' and g.quantity == .75
                             and enter(g, 'b') == 'halt' and g.check_stop(gap, True) == 80.
                             and g.quantity == 0 and enter(g, 'c') == 'halt')
    return out
