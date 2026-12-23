import json
import sqlite3
import unittest

from comparison import Trial, compare, cost_gate
from test_engine import batch, event


class ComparisonTests(unittest.TestCase):
    def test_quiet_or_incomplete_book_rejects_all(self):
        h = [event(i) for i in range(1, 302)]
        for window in (h, h[1:]):
            self.assertEqual(cost_gate(window, (1, 1, -1)), (0, 0, 0))

    def test_cost_threshold_and_direction_symmetry(self):
        for d in (-1, 1):
            h = [event(i) for i in range(1, 302)]
            h[0] = event(1, 100 - d * 0.21)
            h[-1] = event(301, 100 + d * 0.1)
            raw = (d, -d, d)
            self.assertEqual(cost_gate(h, raw), raw)
            self.assertEqual(cost_gate(h, (-d, d, -d)), (0, d, 0))
            h[-1]["asks"][0][0] += 0.009
            self.assertEqual(cost_gate(h, raw), (0, 0, 0))

    def test_thin_book_never_fabricates_exit(self):
        t = Trial(True)
        t.step(batch(1), {})
        b = t.arena.bots[0]
        b.pending = ("BTC", 1)
        t.step(batch(2), {})
        thin = batch(3)
        for level in thin[0]["bids"]:
            level[1] = 0.00001
        self.assertFalse(t.step(thin, {}))
        self.assertEqual(t.arena.ts, 2)
        self.assertEqual(t.thin, 1)
        self.assertTrue(t.step(batch(4), {}))
        self.assertEqual(t.arena.log[0]["reason"], "Datenlücke")
        self.assertEqual(b.model.n, 0)
        self.assertEqual(len(t.arena.history["BTC"]), 1)
        self.assertLess(b.equity, 1000)

    def test_separate_windows_and_no_writes(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.execute("create table ticks(ts integer primary key,batch text)")
        db.executemany("insert into ticks values(?,?)", (
            (i, json.dumps(batch(i))) for i in range(1, 621)
        ))
        db.execute("pragma query_only=ON")
        result = compare(db, 1, 620, 0)
        self.assertEqual([x["runs"][0]["seconds"] for x in result], [620, 310, 310])
        self.assertEqual(result[1]["end"] + 1, result[2]["start"])
        for period in result:
            for run in period["runs"]:
                self.assertEqual(run["asof"], period["end"])
                self.assertEqual([b["equity"] for b in run["bots"]], [1000]*3)
        with self.assertRaises(ValueError):
            compare(db, 1, 621, 0)


class ForwardTests(unittest.TestCase):
    def test_isolated_control_and_no_extra_balance(self):
        from forward import Forward
        from engine import Arena
        from tempfile import TemporaryDirectory
        from pathlib import Path

        with TemporaryDirectory() as path:
            f = Forward(path)
            regular = Arena()
            for ts in range(1, 310):
                events = batch(ts)
                if ts > 296:
                    events[0] = event(ts, 100.1, side=1)
                regular.tick(events)
                f.observe(events)
            self.assertIsNone(f.error)
            self.assertIsNotNone(regular.bots[0].pos)
            self.assertEqual(regular.report("paper"), f.trials[0].arena.report("paper"))
            self.assertIsNone(f.trials[1].arena.bots[0].pos)
            self.assertEqual([x.name for x in Path(path).iterdir()], ["comparison-v1.json"])
            f.observe(batch(320))
            self.assertEqual(f.trials[0].arena.log[-1]["reason"], "Datenlücke")
            self.assertIsNotNone(regular.bots[0].pos)

    def test_error_stops_only_comparison(self):
        from forward import Forward
        from tempfile import TemporaryDirectory

        with TemporaryDirectory() as path:
            f = Forward(path)
            f.observe(batch(1))
            with self.assertLogs(level="ERROR"):
                f.observe(batch(1))
            self.assertEqual(f.error, "ValueError")
            f.observe(batch(2))
            self.assertEqual(f.last, 1)
