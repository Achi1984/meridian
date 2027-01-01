import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from partial_ref import partial


class PartialTest(unittest.TestCase):
    def test_anteil(self):
        self.assertAlmostEqual(partial(250.0, 40.0), 10.0)

    def test_null(self):
        self.assertEqual(partial(0.0, 40.0), 0.0)

    def test_deckel(self):
        self.assertEqual(partial(1000.0, 40.0), 40.0)
        self.assertEqual(partial(5000.0, -7.5), -7.5)

    def test_negatives_pnl(self):
        self.assertAlmostEqual(partial(500.0, -10.0), -5.0)

    def test_ungueltig(self):
        for s, p in [(-0.01, 1.0), (math.nan, 1.0), (math.inf, 1.0),
                     (1.0, math.nan), (1.0, -math.inf), ("1", 1.0), (True, 1.0)]:
            with self.assertRaises(ValueError):
                partial(s, p)


if __name__ == "__main__":
    unittest.main()
