import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reference import independent  # noqa: E402


def bar(o, c):
    return {"open": o, "high": max(o, c), "low": min(o, c), "close": c, "volume": 1.0}


def series(closes, opens=None):
    out, prev = [], closes[0]
    for i, c in enumerate(closes):
        o = opens[i] if opens else prev
        out.append(bar(o, c))
        prev = c
    return out


def rising(n=481, step=0.0001):
    return series([100 * (1 + step * i) for i in range(n)])


class T(unittest.TestCase):
    def test_rising_no_trigger(self):
        r = independent(rising())
        self.assertEqual(r, {"extend": 480, "combo": 480, "trail": 480})

    def test_falling(self):
        r = independent(series([100 - 0.01 * i for i in range(481)]))
        self.assertEqual(r, {"extend": 240, "combo": 240, "trail": 240})

    def test_close209_fails(self):
        c = [100 + 0.01 * i for i in range(481)]
        c[209] = 99.0
        b = series(c)
        self.assertEqual(independent(b)["extend"], 240)

    def test_combo_uses_open5(self):
        b = rising()
        b[5]["open"] = 1000.0
        r = independent(b)
        self.assertEqual(r["extend"], 480)
        self.assertEqual((r["combo"], r["trail"]), (240, 240))

    def test_trail_trigger(self):
        c = [100 + 0.01 * i for i in range(481)]
        b = series(c)
        sigma = math.sqrt(sum(
            math.log(b[i]["close"] / (b[i - 1]["close"] if i else b[0]["open"])) ** 2
            for i in range(240)))
        peak = c[299]
        drop = peak * math.exp(-sigma * 1.01)
        for i in range(300, 481):
            b[i]["close"] = drop
        r = independent(b)
        self.assertEqual(r["trail"], 301)  # Schluss Index 300 = Minute 301
        self.assertEqual(r["combo"], 480)

    def test_short_input(self):
        with self.assertRaises(ValueError):
            independent(rising(480))


if __name__ == "__main__":
    unittest.main()
