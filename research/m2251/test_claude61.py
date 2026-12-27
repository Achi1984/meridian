import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from claude61 import counts


class T(unittest.TestCase):
    def test_basis(self):
        a = [-1, -2, 1, -1, -1, -1]
        b = [-1, -3, -1, 2, -1, -1]
        self.assertEqual(counts(a, b), (5, 5, 4, 2, (-1 - 3 + 2 - 1 - 1) / 5))

    def test_none(self):
        self.assertEqual(counts([1, 0.0], [-1, -1]), (0, 2, 0, 0, None))

    def test_null_ist_kein_verlust(self):
        self.assertEqual(counts([0], [0])[:4], (0, 0, 0, 0))

    def test_ungueltig(self):
        for a, b in [([], []), ([1], [1, 2]), ([math.nan], [1]), ([1], [math.inf]),
                     ([True], [1]), (["x"], [1]), (None, [1]), ([1], 5)]:
            with self.assertRaises(ValueError):
                counts(a, b)


if __name__ == "__main__":
    unittest.main()
