import unittest
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

from risk import Gate, Snapshot, Ticket

NOW = datetime(2026, 1, 1, 9, tzinfo=timezone.utc)
S = Snapshot(NOW, NOW, 1000, 1000, 1000)
T = Ticket('a', 'test.v1', 'A', 'crypto', 'long', 1, 100, 96, 1)
B = replace(T, key='b', symbol='B', group='other')


class RiskTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.kill = Path(tmp.name)/'KILL'
        self.gate = Gate([T.strategy], self.kill)

    def test_flash_crash(self):
        self.gate.reserve(T, S)
        self.assertEqual(self.gate.observe(replace(S, equity=850)), 'drawdown')
        self.assertEqual(self.gate.reserve(B, S), 'drawdown')

    def test_feed_boundary(self):
        self.assertEqual(self.gate.reserve(T, replace(S, feed=NOW-timedelta(seconds=60))), 'stale')

    def test_restart(self):
        self.assertEqual(self.gate.reserve(T, S), 'reserved')
        new = Gate.restore(self.gate.dump(), [T.strategy], self.kill)
        self.assertEqual(new.reserve(T, S), 'duplicate')
        new.close(T.key, confirmed_flat=True)
        self.assertEqual(new.reserve(T, S), 'duplicate')

    def test_stop(self):
        self.assertEqual(self.gate.reserve(replace(T, stop=101), S), 'stop')
        self.gate.reserve(T, S)
        self.assertEqual(self.gate.fill(T.key, 1, 0), 'unprotected')
        self.assertEqual(self.gate.reserve(B, S), 'unprotected')

    def test_timeout(self):
        self.gate.reserve(T, S)
        self.gate.timeout(T.key)
        new = Gate.restore(self.gate.dump(), [T.strategy], self.kill)
        self.assertEqual(new.reserve(B, S), 'unknown')

    def test_time(self):
        self.assertEqual(self.gate.reserve(T, replace(S, now=NOW.replace(tzinfo=None))), 'time')

    def test_partial(self):
        self.gate.reserve(T, S)
        self.assertEqual(self.gate.fill(T.key, .5, .5), 'covered')
        self.assertEqual(self.gate.reserve(replace(B, group=T.group), S), 'group')
        self.assertEqual(self.gate.fill(T.key, .4, .4), 'inconsistent')

    def test_day(self):
        self.assertEqual(self.gate.reserve(T, replace(S, equity=970)), 'daily')

    def test_kill(self):
        self.kill.touch()
        self.assertEqual(self.gate.reserve(T, S), 'kill')
        self.kill.unlink()
        self.assertEqual(self.gate.reserve(T, S), 'kill')

    def test_limits(self):
        self.assertEqual(self.gate.reserve(replace(T, strategy='unknown'), S), 'unverified')
        self.assertEqual(self.gate.reserve(replace(T, costs=float('nan')), S), 'invalid')
        self.assertEqual(self.gate.reserve(replace(T, costs=1.01), S), 'group')
        self.assertEqual(self.gate.reserve(replace(T, qty=11), S), 'gross')
        self.assertEqual(self.gate.reserve(T, S), 'reserved')
        self.assertEqual(self.gate.reserve(replace(B, symbol=T.symbol), S), 'group_conflict')
        self.assertEqual(self.gate.reserve(B, S), 'reserved')
        c = replace(T, key='c', symbol='C', group='third')
        self.assertEqual(self.gate.reserve(replace(c, costs=1.01), S), 'total')
        self.assertEqual(self.gate.reserve(c, S), 'reserved')
        self.assertEqual(self.gate.reserve(replace(c, key='d'), S), 'slots')

    def test_missing_approval(self):
        self.assertEqual(Gate([], self.kill).reserve(T, S), 'unverified')
        self.gate.reserve(T, S)
        self.assertEqual(Gate.restore(self.gate.dump(), [], self.kill).halt, 'removed_winner')
