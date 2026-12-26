import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reference import independent  # noqa: E402


def bars(n=481, price=100.0, closes=None, opens=None):
    out = []
    for i in range(n):
        c = price
        o = price
        if closes and i in closes:
            c = closes[i]
        if opens and i in opens:
            o = opens[i]
        out.append({"open": o, "high": max(o, c), "low": min(o, c), "close": c, "volume": 1.0})
    return out


class ReferenceTest(unittest.TestCase):
    def test_c210_below_entry_still_extends(self):
        b = bars(opens={0: 100.0}, closes={209: 99.0, 239: 101.0})
        r = independent(b)
        self.assertEqual(r["extend"], 480)
        self.assertEqual(r["combo"], 480)

    def test_c210_above_c240_no_extension(self):
        b = bars(opens={0: 100.0}, closes={209: 102.0, 239: 101.0})
        r = independent(b)
        self.assertEqual(r, {"extend": 240, "combo": 240, "trail": 240})

    def test_c240_not_above_entry(self):
        b = bars(opens={0: 100.0}, closes={209: 90.0, 239: 100.0})
        self.assertEqual(independent(b)["extend"], 240)

    def test_combo_uses_b5_open(self):
        b = bars(opens={0: 100.0, 5: 105.0}, closes={209: 99.0, 239: 101.0})
        r = independent(b)
        self.assertEqual(r["extend"], 480)
        self.assertEqual(r["combo"], 240)
        self.assertEqual(r["trail"], 240)

    def test_trail_without_trigger(self):
        b = bars(opens={0: 100.0}, closes={209: 99.0, 239: 101.0})
        # Beim Preis 100 bleibt sigma 0.0 bis auf die Sprünge; hier Sprünge klein halten
        r = independent(b)
        # sigma > 0 (Sprung 99->101 etc.), Kurs fällt ab 240 nicht -> kein Trigger
        self.assertEqual(r["trail"], 480)

    def test_trail_trigger_minute_and_index(self):
        b = bars(opens={0: 100.0}, closes={209: 99.0})
        for i in range(239, 481):
            b[i]["close"] = 101.0
            b[i]["open"] = 101.0
        sigma = math.sqrt(math.log(99 / 100.0) ** 2 + math.log(100 / 99.0) ** 2
                          + math.log(101 / 100.0) ** 2 + math.log(100 / 101.0) ** 2)
        # Schluss der Minute 300 (Index 299) fällt um mehr als sigma
        drop = 101.0 * math.exp(-sigma * 1.01)
        b[299]["close"] = drop
        self.assertEqual(independent(b)["trail"], 300)

    def test_trail_peak_includes_minute_240_and_later_highs(self):
        b = bars(opens={0: 100.0}, closes={209: 99.0})
        for i in range(239, 481):
            b[i]["close"] = 101.0
        sigma = math.sqrt(math.log(99 / 100.0) ** 2 + math.log(100 / 99.0) ** 2
                          + math.log(101 / 100.0) ** 2 + math.log(100 / 101.0) ** 2)
        b[249]["close"] = 101.0 * math.exp(sigma * 0.6)   # neues Hoch
        b[259]["close"] = 101.0 * math.exp(sigma * 0.6 - sigma * 1.01)  # Rückgang vom Hoch
        self.assertEqual(independent(b)["trail"], 260)

    def test_too_short(self):
        with self.assertRaises(ValueError):
            independent(bars(n=480))


if __name__ == "__main__":
    unittest.main()
