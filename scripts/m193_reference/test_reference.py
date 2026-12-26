import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reference import exit_at  # noqa: E402


def bars(n=130, price=100.0, vol=10.0):
    return [{"open": price, "close": price, "volume": vol} for _ in range(n)]


class ExitAtTest(unittest.TestCase):
    def test_before_100_none(self):
        self.assertIsNone(exit_at(bars(), 99))

    def test_too_close_to_end_none(self):
        b = bars(130)
        self.assertIsNone(exit_at(b, 114))
        self.assertEqual(exit_at(b, 113), 129)

    def test_time_exit(self):
        self.assertEqual(exit_at(bars(), 100), 116)

    def test_volume_trigger(self):
        b = bars()
        b[105]["close"] = 103.0  # Hoch >= 1.02
        b[106]["close"] = 101.0  # <= 0.99*103=101.97
        b[106]["volume"] = 5.0   # unter Median 10
        for k in range(100, 106):
            b[k]["close"] = 103.0
        self.assertEqual(exit_at(b, 100), 107)

    def test_trend_trigger_without_volume(self):
        b = bars()
        for k in range(101, 106):
            b[k]["close"] = 103.0 + k * 0.001
        b[106]["close"] = 101.0
        b[102]["close"] = 105.0
        b[104]["close"] = 105.0
        self.assertEqual(exit_at(b, 100), 107)

    def test_no_trigger_without_gain(self):
        b = bars()
        b[106]["close"] = 98.0
        b[106]["volume"] = 1.0
        for k in range(107, 116):
            b[k]["close"] = 100.0
        self.assertEqual(exit_at(b, 100), 116)

    def test_no_trigger_without_drawdown(self):
        b = bars()
        b[105]["close"] = 103.0
        b[106]["close"] = 102.5
        b[106]["volume"] = 1.0
        for k in range(107, 116):
            b[k]["close"] = 103.0
        self.assertEqual(exit_at(b, 100), 116)

    def test_volume_median_excludes_k(self):
        b = bars()
        for k in range(100, 106):
            b[k]["close"] = 103.0
        b[106]["close"] = 101.0
        b[106]["volume"] = 10.0  # gleich Median, nicht darunter
        b[102]["close"] = 100.0  # close[106]=101 > close[102]=100: kein Trendbruch
        for k in range(107, 116):
            b[k]["close"] = 103.0
        self.assertEqual(exit_at(b, 100), 116)


if __name__ == "__main__":
    unittest.main()
