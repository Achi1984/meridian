import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kref import fraction  # noqa: E402


class FractionTest(unittest.TestCase):
    def test_zu_wenig_daten(self):
        self.assertEqual(fraction([0.01] * 29), 0)
        self.assertEqual(fraction([]), 0)

    def test_zweites_moment_null(self):
        self.assertEqual(fraction([0.0] * 40), 0)

    def test_formel(self):
        xs = [0.01, -0.005] * 15  # n=30, mean=0.0025, m2=6.25e-5
        expected = 0.25 * 0.0025 / 6.25e-5 * 30 / 60  # 5.0 -> Kappung
        self.assertEqual(fraction(xs), 0.10)
        self.assertAlmostEqual(expected, 5.0)
        ys = [0.02, -0.0195] * 15  # klein positiv
        m = sum(ys) / 30
        m2 = sum(y * y for y in ys) / 30
        self.assertAlmostEqual(fraction(ys), 0.25 * m / m2 * 0.5)
        self.assertLess(fraction(ys), 0.10)
        self.assertGreater(fraction(ys), 0)

    def test_negativ_wird_null(self):
        self.assertEqual(fraction([-0.01] * 30), 0)

    def test_kappung(self):
        self.assertEqual(fraction([0.01] * 100), 0.10)

    def test_generator(self):
        self.assertEqual(fraction(0.01 for _ in range(100)), 0.10)


if __name__ == "__main__":
    unittest.main()
