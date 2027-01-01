import unittest
from unittest.mock import patch
from collections import deque
from challenger import gate, Candidate
from test_engine import event


class ChallengerTest(unittest.TestCase):
    def setUp(self):
        self.h = deque([event(t) for t in range(1,302)], maxlen=301)
        self.a = Candidate("S1", {"BTC":self.h})

    def test_selective_confirmation(self):
        for d in (-1, 1):
            self.h[0] = event(1, 100 - d * .45)
            self.h[-1] = event(301, 100 + d * .05)
            self.assertEqual(gate(self.h, d, self.a), "60s-Kosten")
            self.assertIsNone(gate(self.h, d, Candidate("S2", {})))
            self.h[-1] = event(301, 100 + d * .21)
            self.h[-11] = event(291, 100 + d * .24)
            self.assertEqual(gate(self.h, d, self.a), "10s-Bestätigung")
            self.h[-11] = event(291)
            self.assertIsNone(gate(self.h, d, self.a))

    def test_order_and_exit(self):
        self.h[-1] = event(301,100.45)
        def step(ideas):
            e = self.h[-1]
            self.a.step(e["ts"], {"BTC": e}, ideas, [])
        step([("BTC",1)])
        self.assertEqual(self.a.pending, ("BTC",1))
        self.h.append(event(302,100.46))
        step([])
        self.assertIsNotNone(self.a.pos)
        self.a.pending = "Datenlücke"
        self.h.clear()
        self.h.append(event(305,100.47))
        with patch("challenger.gate", side_effect=AssertionError):
            step([])
        self.assertEqual(self.a.trades, 1)

    def test_second_check(self):
        self.h[-1] = event(301,100.45)
        self.a.step(301, {"BTC": self.h[-1]}, [("BTC",1)], [])
        self.h.append(event(302))
        self.a.step(302, {"BTC": self.h[-1]}, [], [])
        self.assertFalse(self.a.pos)
        self.assertEqual(self.a.blocks["Fill/60s-Kosten"],1)

    def test_isolated_variant(self):
        from forward import Forward
        from test_engine import batch
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as path:
            f = Forward(path)
            with patch.object(f, "publish"):
                f.observe(batch(1))
                self.assertEqual(f.summary()["candidate"]["asof"], 1)
                with patch.object(f.candidate, "step", side_effect=ValueError):
                    with self.assertLogs(level="ERROR"):
                        f.observe(batch(2))
                f.observe(batch(3))
                self.assertIsNone(f.summary()["candidate"])
                self.assertEqual([x.arena.ts for x in f.trials], [3,3])
                self.assertIsNone(f.error)
