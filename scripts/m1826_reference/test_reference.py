import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reference import cohort, holm, shapley  # noqa: E402


class ShapleyTest(unittest.TestCase):
    def test_efficiency(self):
        e, l = [4, 2.5, 1000, 0.01], [6, 3, 800, 0.02]
        diff = math.prod(l) - math.prod(e)
        self.assertAlmostEqual(sum(shapley(e, l)), diff, places=9)

    def test_single_factor_change(self):
        out = shapley([2, 3, 4, 5], [2, 3, 4, 7])
        self.assertAlmostEqual(out[3], 2 * 3 * 4 * 2)
        for i in range(3):
            self.assertAlmostEqual(out[i], 0.0)

    def test_identical_is_zero(self):
        self.assertEqual(shapley([1, 2, 3, 4], [1, 2, 3, 4]), [0.0] * 4)

    def test_symmetry(self):
        out = shapley([1, 1, 1, 1], [2, 2, 2, 2])
        for c in out:
            self.assertAlmostEqual(c, 15 / 4)

    def test_two_factor_interaction_split_equally(self):
        out = shapley([1, 1, 1, 1], [3, 3, 1, 1])
        self.assertAlmostEqual(out[0], 4.0)
        self.assertAlmostEqual(out[1], 4.0)

    def test_length_checked(self):
        with self.assertRaises(ValueError):
            shapley([1, 2, 3], [1, 2, 3])


class HolmTest(unittest.TestCase):
    def test_known_values(self):
        self.assertEqual(holm([0.01, 0.04, 0.03]), [0.03, 0.06, 0.06])

    def test_monotone_and_cap(self):
        self.assertEqual(holm([0.5, 0.9]), [1.0, 1.0])

    def test_order_preserved_and_ties(self):
        self.assertEqual(holm([0.02, 0.02]), [0.04, 0.04])

    def test_empty_and_single(self):
        self.assertEqual(holm([]), [])
        self.assertEqual(holm([0.3]), [0.3])

    def test_never_below_raw(self):
        p = [0.001, 0.2, 0.049, 0.7, 0.01]
        for a, b in zip(holm(p), p):
            self.assertGreaterEqual(a, b)

    def test_invalid(self):
        for bad in ([-0.1], [1.1], [float("nan")]):
            with self.assertRaises(ValueError):
                holm(bad)


class CohortTest(unittest.TestCase):
    def test_basic(self):
        self.assertEqual(cohort([10.0, -4.0, -1.0]), (5.0, 3, 1))
        self.assertEqual(cohort([-2.0, 1.0]), (-1.0, 2, -1))

    def test_empty_and_zero(self):
        self.assertEqual(cohort([]), (0.0, 0, 0))
        self.assertEqual(cohort([1.5, -1.5]), (0.0, 2, 0))

    def test_exact_sum(self):
        # Exakte Summe der Float-Werte: zehn 0.1 liegen minimal über 1.0, kein Toleranzband.
        self.assertEqual(cohort([0.1] * 10 + [-1.0])[2], 1)

    def test_nonfinite(self):
        with self.assertRaises(ValueError):
            cohort([1.0, float("inf")])


if __name__ == "__main__":
    unittest.main()
