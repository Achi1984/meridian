import asyncio
import json
import tempfile
import unittest
from pathlib import Path

from engine import SYMS, Arena, Bot, fill, signals, validate
from runner import run


def event(t, price=100, s="BTC", side=0):
    return {
        "ts": t,
        "symbol": s,
        "buy": 1 + side,
        "sell": 1 - side,
        "bids": [[price - 0.005 - 0.01 * i, 10 + 8 * side] for i in range(5)],
        "asks": [[price + 0.005 + 0.01 * i, 10 - 8 * side] for i in range(5)],
        "rate": 0.0001,
        "funding_ts": 86400,
    }


def batch(t):
    return [event(t, s=s) for s in SYMS]


class Tests(unittest.TestCase):
    def test_signals(self):
        for d in (-1, 1):
            h = [event(t) for t in range(1, 302)]
            self.assertEqual(signals(h), (0, 0, 0))
            h[-5:] = [event(t, 100 + d * 0.1, side=d) for t in range(297, 302)]
            self.assertEqual(signals(h), (d, 0, 0))
            h[-1]["buy" if d == 1 else "sell"] = 100
            self.assertEqual(signals(h), (d, 0, d))
            h[-4] = event(298, 100 - d * 0.1, side=d)
            h[-1] = event(301, 100.01 * d if d == 1 else 99.99, side=d)
            self.assertEqual(signals(h)[1], d)

    def test_crossed_and_bad_inputs(self):
        for key, value in [
            ("buy", -1),
            ("sell", float("nan")),
            ("funding_ts", 1),
            ("asks", event(1)["bids"]),
            ("bids", []),
        ]:
            with self.assertRaises(ValueError):
                validate({**event(1), key: value})

    def test_batch(self):
        a = Arena()
        a.tick(batch(1))
        for bad in [batch(1), batch(3), batch(2)[:2], [event(2)] * 3]:
            with self.assertRaises(ValueError):
                a.tick(bad)

    def test_depth(self):
        for d in (1, -1):
            f = fill(event(1), d, 15)
            self.assertAlmostEqual(f[2], 0.075)
            self.assertAlmostEqual(abs(f[0] - 100) * 15, f[2] + f[3])
            with self.assertRaises(ValueError):
                fill(event(1), d, 51)

    def test_latency_pnl_both_directions(self):
        for d in (-1, 1):
            b = Bot("S1")
            log = []
            for t, p in enumerate([99, 100, 100 + d, 100 + d * 0.8], 1):
                b.step(t, {"BTC": event(t, p)}, [("BTC", d)], log)
                if t == 1:
                    self.assertIsNone(b.pos)
                if t == 2:
                    self.assertLessEqual(b.pos["qty"] * 0.0048 * 100, 2.51)
                if t == 3:
                    self.assertEqual(b.pending, "Ziel")
            self.assertEqual(log[0]["opened"], 2)
            self.assertEqual(log[0]["ts"], 4)
            self.assertAlmostEqual(
                b.cash - 1000, 0.8 * log[0]["qty"] - b.fees - b.spread - b.slip
            )
            self.assertEqual(b.wins, 1)

    def test_daily_halt_and_funding(self):
        b = Bot("S2")
        log = []
        b.step(1, {"BTC": {**event(1), "funding_ts": 100}}, [("BTC", 1)], log)
        self.assertIsNone(b.pending)
        for t in range(2, 40):
            b.step(t, {"BTC": event(t, 100 if t < 4 else 94)}, [("BTC", 1)], log)
        self.assertTrue(b.paused)
        self.assertEqual(b.trades, 1)
        self.assertIsNone(b.pending)

    def test_replay_halts(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "out"
            path = Path(td) / "source"
            path.write_text("\n".join(json.dumps(batch(t)) for t in [1, 3]))
            with self.assertRaises(ValueError):
                asyncio.run(run(out, path))
            status = json.loads((out / "status.json").read_text())
            self.assertEqual(status["bots"][0]["state"], "Datenstopp")
            self.assertEqual(status["asof"], 1)
            with self.assertRaises(FileExistsError):
                asyncio.run(run(out, path))

    def test_deadline_revision(self):
        a = Arena()
        a.tick(batch(1))
        a.bots[0].pending = ("BTC", 1)
        a.tick(batch(2))
        data = batch(3)
        data[0]["funding_ts"] = 4
        a.tick(data)
        with self.assertRaises(ValueError):
            a.tick(batch(4))
        self.assertEqual(a.ts, 3)
        self.assertFalse(a.log)

    def test_exit_depth_failure_atomic(self):
        a = Arena()
        a.tick(batch(1))
        a.bots[2].pending = ("BTC", 1)
        a.tick(batch(2))
        before = a.report("paper")
        data = batch(3)
        for level in data[0]["bids"]:
            level[1] = 0.0001
        with self.assertRaises(ValueError):
            a.tick(data)
        self.assertEqual(a.report("paper"), before)

    def test_timeout_and_lot(self):
        a = Arena()
        a.tick(batch(1))
        a.bots[1].pending = ("SOL", -1)
        for t in range(2, 303):
            a.tick(batch(t))
        (trade,) = a.log
        self.assertEqual(trade["reason"], "Zeitlimit")
        self.assertEqual(trade["ts"] - trade["opened"], 300)
        self.assertAlmostEqual(trade["qty"] * 100, round(trade["qty"] * 100))

    def test_shadow_only_learns_after_close(self):
        b = Bot("S1")
        log = []
        for t in (1, 2, 3):
            b.step(t, {"BTC": event(t, 101 if t == 3 else 100)}, [("BTC", 1)], log)
            self.assertEqual(b.model.n, 0)
        b.step(4, {"BTC": event(4, 101)}, [], log)
        self.assertEqual(log[0]["forecast"], 0.5)
        self.assertEqual(b.model.n, 1)
        self.assertEqual(b.model.report()["brier"], 0.25)
        self.assertEqual(b.model.report()["baseline"], 0.25)

    def test_end_to_end_and_deterministic_replay(self):
        with tempfile.TemporaryDirectory() as td:
            tape = Path(td) / "source"
            with tape.open("w") as f:
                for t in range(1, 306):
                    data = batch(t)
                    if 297 <= t <= 302:
                        data[0] = event(t, 100.1, side=1)
                        data[0]["buy"] = 100
                    if t >= 303:
                        data[0] = event(t, 101)
                    print(json.dumps(data), file=f)
            first = asyncio.run(run(Path(td) / "first", tape))
            second = asyncio.run(
                run(Path(td) / "second", Path(td) / "first/ticks.jsonl")
            )
            self.assertEqual(first, second)
            self.assertEqual([b["trades"] for b in first["bots"]], [1, 0, 1])
            for b in first["bots"]:
                self.assertAlmostEqual(b["equity"], 1000 + b["realized"])
            self.assertEqual(first["recent"][0]["opened"], 302)
            self.assertEqual(first["recent"][0]["ts"], 304)
