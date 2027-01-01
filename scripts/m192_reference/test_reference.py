import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reference import exits  # noqa: E402


def bars(closes, opens=None):
    opens = opens or closes
    return [{"open": float(o), "close": float(c)} for o, c in zip(opens, closes)]


class ExitsTest(unittest.TestCase):
    def test_fixed(self):
        b = bars([100] * 40)
        self.assertEqual(exits(b, [0, 5, 16, 17], False), [(0, 16), (16, 32)])

    def test_no_entry_near_end(self):
        b = bars([100] * 20)
        self.assertEqual(exits(b, [3, 4], False), [(3, 19)])
        self.assertEqual(exits(b, [4], False), [])

    def test_trail_exit_next_open(self):
        c = [100] * 30
        c[2] = 103   # scharf
        c[3] = 104   # Hoch
        c[4] = 102.9  # <= 0.99*104 = 102.96
        self.assertEqual(exits(bars(c), [0], True), [(0, 5)])

    def test_trail_not_armed(self):
        c = [100] * 30
        c[2] = 101
        c[3] = 99.9  # unter 0.99*101, aber nie scharf
        self.assertEqual(exits(bars(c), [0], True), [(0, 16)])

    def test_trail_same_bar_no_trigger(self):
        c = [100] * 30
        c[1:] = [102] * 29
        self.assertEqual(exits(bars(c), [0], True), [(0, 16)])

    def test_trail_last_bar_capped(self):
        c = [100] * 30
        c[14] = 103
        c[15] = 101
        self.assertEqual(exits(bars(c), [0], True), [(0, 16)])

    def test_reentry_after_trail_exit(self):
        c = [100] * 40
        c[1] = 103
        c[2] = 101  # Ausstieg bei 3
        self.assertEqual(exits(bars(c), [0, 2, 3], True), [(0, 3), (3, 19)])


if __name__ == "__main__":
    unittest.main()
