import json
from pathlib import Path
import unittest
from aurum import replay


class Tests(unittest.TestCase):
    def setUp(self):
        self.c = json.loads(Path(__file__).with_name("cases.json").read_text())[0]
        self.e = self.c["events"][0]
        self.s = self.e["snapshot"]

    def first(self):
        self.c["events"] = [self.e]
        return replay(self.c)[0][2]

    def test_trace(self):
        self.assertEqual(
            replay(self.c),
            [
                ["1", "trimmed", 6, 3, 8, 0],
                ["2", "capacity", 0, 3, 8, 0],
                ["3", "fill", 0, 5, 6, 0],
                ["4", "cancel", 0, 5, 4, 0],
                ["5", "capacity", 0, 5, 4, 0],
                ["6", "trimmed", 5, 5, 4, 5],
                ["7", "capacity", 0, 5, 4, 5],
                ["8", "trimmed", 1, 5, 5, 5],
                ["9", "fill", 0, 1, 5, 1],
                ["10", "missing_or_invalid", 0, 1, 5, 1],
                ["11", "trimmed", 2, 1, 7, 1],
            ],
        )

    def test_ceiling(self):
        self.s["balance"] = "999999"
        self.s["max_price"] = "4000"
        self.assertEqual(self.first(), 5)
        self.s["max_price"] = "4000.00000001"
        self.assertEqual(self.first(), 4)

    def test_balance(self):
        self.s["balance"] = "54000"
        self.assertEqual(self.first(), 1)
        self.s["balance"] = "53999.99"
        self.assertEqual(self.first(), 0)

    def test_other(self):
        for cap, n in [("0", 0), ("21600", 1), ("21599.99", 0), ("25200", 2)]:
            self.s["other_caps_usd"] = ["32000", cap]
            self.assertEqual(self.first(), n)

    def test_minimum(self):
        self.c["minimum_ticks"] = 7
        self.assertEqual(self.first(), 0)

    def test_bad_input(self):
        for k in list(self.s):
            v = self.s.pop(k)
            self.assertEqual(self.first(), 0)
            self.s[k] = v
        for x in ("NaN", "0", 0.0, True, "-2", "1e300", None, "3499"):
            self.s["max_price"] = x
            self.assertEqual(self.first(), 0)

    def test_scope(self):
        for k, v in [
            ("mode", "live"),
            ("agent", "D2"),
            ("quote_ccy", "EUR"),
            ("step", "0"),
            ("position", -1),
        ]:
            old = self.c[k]
            self.c[k] = v
            with self.assertRaises(ValueError):
                replay(self.c)
            self.c[k] = old

    def test_bad_sequence(self):
        for i, k, v in [
            (1, "id", "A"),
            (2, "ticks", 7),
            (3, "id", "Q"),
            (4, "time", 1),
            (5, "reduce_only", False),
            (6, "event", "1"),
        ]:
            e = self.c["events"][i]
            old = e[k]
            e[k] = v
            with self.assertRaises(ValueError):
                replay(self.c)
            e[k] = old

    def test_over_limit(self):
        self.c["position"] = 40
        self.c["events"] = [self.e, self.c["events"][5]]
        self.assertEqual([x[2] for x in replay(self.c)], [0, 7])

    def test_still_reserved(self):
        self.c["events"] = self.c["events"][:3] + [
            dict(self.e, time=11, event="x", id="x", snapshot=dict(self.s, asof=11))
        ]
        self.assertEqual(replay(self.c)[-1][2], 0)

    def test_existing_higher_ceiling(self):
        self.c["pending"][0]["max_price"] = "5500"
        self.assertEqual(self.first(), 5)
        del self.c["pending"][0]["max_price"]
        with self.assertRaises(KeyError):
            self.first()

    def test_invalid_pending(self):
        for p in ({}, None, [dict(id="x", side="reduce", ticks=1)]):
            self.c["pending"] = p
            with self.assertRaises(ValueError):
                self.first()
