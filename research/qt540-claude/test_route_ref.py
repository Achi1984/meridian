import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from route_ref import route


class RouteTest(unittest.TestCase):
    def test_taker_ab_fuenf(self):
        self.assertEqual(route(5, 0, 2.0, 7.0), 7.0)
        self.assertEqual(route(100.0, 10, 2.0, -1.5), -1.5)

    def test_maker_skaliert(self):
        self.assertAlmostEqual(route(4.999, 500, 2.0, 7.0), 1.0)
        self.assertEqual(route(0, 0, 2.0, 7.0), 0.0)

    def test_maker_gedeckelt(self):
        self.assertEqual(route(1, 1000, 2.0, 7.0), 2.0)
        self.assertEqual(route(1, 5000, 2.0, 7.0), 2.0)
        self.assertEqual(route(1, 5000, -2.0, 7.0), -2.0)

    def test_ungueltig(self):
        bad = [float("nan"), float("inf"), -float("inf")]
        for b in bad:
            for args in [(b, 1, 1, 1), (1, b, 1, 1), (1, 1, b, 1), (1, 1, 1, b)]:
                with self.assertRaises(ValueError):
                    route(*args)
        for args in [(-1, 1, 1, 1), (1, -1, 1, 1), ("1", 1, 1, 1), (None, 1, 1, 1), (True, 1, 1, 1)]:
            with self.assertRaises(ValueError):
                route(*args)

    def test_taker_zweig_prueft_alles(self):
        with self.assertRaises(ValueError):
            route(10, float("nan"), 1, 1)


if __name__ == "__main__":
    unittest.main()
