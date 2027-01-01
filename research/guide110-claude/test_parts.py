import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from parts import parts  # noqa: E402


class PartsTest(unittest.TestCase):
    def test_long(self):
        p, f, c = parts("long", 100, 110, 90, 0.5, 5)
        d = 10 + 0.16
        self.assertAlmostEqual(p, 10 / d)
        self.assertAlmostEqual(f, 0.5 / d)
        self.assertAlmostEqual(c, -0.0005 * 210 / d)

    def test_short(self):
        p, f, c = parts("short", 100, 90, 110, -0.2, 10)
        d = 10.16
        self.assertAlmostEqual(p, 10 / d)
        self.assertAlmostEqual(f, -0.2 / d)
        self.assertAlmostEqual(c, -0.001 * 190 / d)

    def test_stop_out_is_about_minus_one_r(self):
        p, _, _ = parts("long", 100, 90, 90, 0, 0)
        self.assertAlmostEqual(p, -10 / 10.16)
        self.assertLess(p, 0)

    def test_stress(self):
        p, f, c = parts("short", 100, 150, 101, -5, 50)
        d = 1.16
        self.assertAlmostEqual(p, -50 / d)
        self.assertAlmostEqual(f, -5 / d)
        self.assertAlmostEqual(c, -0.005 * 250 / d)
        self.assertLessEqual(c, 0)
        self.assertTrue(all(math.isfinite(x) for x in (p, f, c)))

    def test_zero_cost_and_funding(self):
        self.assertEqual(parts("long", 100, 100, 99, 0, 0)[1:], (0.0, -0.0))

    def test_validation(self):
        bad = [
            ("up", 100, 100, 90, 0, 0),
            ("long", 0, 100, 90, 0, 0),
            ("long", 100, 100, 100, 0, 0),
            ("long", 100, 100, 110, 0, 0),
            ("short", 100, 100, 90, 0, 0),
            ("long", 100, 100, 90, 0, -1),
            ("long", 100, float("nan"), 90, 0, 0),
            ("long", 100, 100, 90, float("inf"), 0),
            ("long", 100, 100, 90, True, 0),
            ("long", "100", 100, 90, 0, 0),
        ]
        for a in bad:
            with self.assertRaises(ValueError, msg=str(a)):
                parts(*a)


if __name__ == "__main__":
    unittest.main()
