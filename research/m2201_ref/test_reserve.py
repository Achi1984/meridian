import math
import unittest

from research.m2201_ref.reserve import weight


class ReserveTest(unittest.TestCase):
    def test_target_begrenzt(self):
        self.assertEqual(weight(10, 10, 0, 0, 0.5), 0.5)

    def test_formel(self):
        self.assertAlmostEqual(weight(10, 10, 6, 5, 1), (8 - 6) / 10)

    def test_untergrenze_null(self):
        self.assertEqual(weight(10, 10, 10, 10, 1), 0)

    def test_planned_zaehlt(self):
        self.assertAlmostEqual(weight(10, 10, 0, 7, 1), 0.1)

    def test_ungueltig(self):
        for a in [(-1, 1, 0, 0, 0), (1, 0, 0, 0, 0), (1, 1, 2, 0, 0), (1, 1, 0, -1, 0),
                  (1, 1, 0, 2, 0), (1, 1, 0, 0, 1.1), (1, 1, 0, 0, -0.1),
                  (math.nan, 1, 0, 0, 0), (1, math.inf, 0, 0, 0), (1, 1, 0, 0, None),
                  (1, 1, True, 0, 0), ("1", 1, 0, 0, 0)]:
            with self.subTest(a=a), self.assertRaises(ValueError):
                weight(*a)


if __name__ == "__main__":
    unittest.main()
