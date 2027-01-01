import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reference import independent  # noqa: E402


def bars(closes, opens=None, n=481):
    out = []
    for i in range(n):
        c = closes(i)
        o = opens(i) if opens else c
        out.append({"open": o, "high": max(o, c), "low": min(o, c), "close": c, "volume": 1.0})
    return out


class T(unittest.TestCase):
    def test_flat_defaults(self):
        r = independent(bars(lambda i: 100.0))
        self.assertEqual(r, {"e10": 240, "e15": 240, "e20": 240, "e30": 240,
                             "delay": 240, "extend": 240, "protect": 240})

    def test_too_short(self):
        with self.assertRaises(ValueError):
            independent(bars(lambda i: 100.0, n=480))

    def test_falling_exits(self):
        r = independent(bars(lambda i: 100.0 - i * 0.01, opens=lambda i: 100.0 - i * 0.01 + 0.005))
        self.assertEqual((r["e10"], r["e15"], r["e20"], r["e30"], r["delay"]), (10, 15, 20, 30, 25))
        self.assertEqual(r["extend"], 240)

    def test_extend(self):
        r = independent(bars(lambda i: 100.0 + i * 0.01, opens=lambda i: 100.0 + i * 0.01 - 0.005))
        self.assertEqual(r["extend"], 480)
        self.assertEqual(r["e10"], 240)

    def test_protect_first_checkpoint(self):
        def c(i):
            # Anstieg bis nach 40 Min, bei k=45 Schluss unter Schluss nach 40
            return 101.0 + i * 0.01 if i < 39 else 101.0 + 39 * 0.01 - (i - 39) * 0.001
        r = independent(bars(c, opens=lambda i: 100.0))
        self.assertEqual(r["protect"], 45)

    def test_no_future_information(self):
        base = bars(lambda i: 100.0 - i * 0.01, opens=lambda i: 100.0 - i * 0.01 + 0.005)
        mod = [dict(x) for x in base]
        for x in mod[31:]:
            x["close"] = 1000.0
        a, b = independent(base), independent(mod)
        for key in ("e10", "e15", "e20", "e30", "delay"):
            self.assertEqual(a[key], b[key])


if __name__ == "__main__":
    unittest.main()
