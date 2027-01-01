import math
import unittest

from equal_ref import scaled


class ScaledTest(unittest.TestCase):
    def test_full_budget_is_plain_sum(self):
        self.assertAlmostEqual(scaled([(100, 0.10), (300, -0.05)], 400), -5.0)

    def test_half_budget_halves_profit(self):
        self.assertAlmostEqual(scaled([(100, 0.10), (300, -0.05)], 200), -2.5)

    def test_proportional_not_first_leg_only(self):
        # Faktor 0.5: 50*0.2 + 150*0.0 = 10
        self.assertAlmostEqual(scaled([(100, 0.2), (300, 0.0)], 200), 10.0)

    def test_zero_budget(self):
        self.assertEqual(scaled([(100, 0.1)], 0), 0.0)
        self.assertEqual(scaled([], 0), 0.0)

    def test_single_leg_loss(self):
        self.assertAlmostEqual(scaled([(1000, -0.01)], 500), -5.0)

    def test_out_of_range_raises(self):
        with self.assertRaises(ValueError):
            scaled([(100, 0.1)], 100.01)
        with self.assertRaises(ValueError):
            scaled([(100, 0.1)], -1)
        with self.assertRaises(ValueError):
            scaled([], 1)

    def test_invalid_legs_raise(self):
        for bad in ([(0, 0.1)], [(-5, 0.1)], [(math.nan, 0.1)], [(10, math.inf)]):
            with self.assertRaises(ValueError):
                scaled(bad, 0)
        with self.assertRaises(ValueError):
            scaled([(10, 0.1)], math.nan)

    def test_input_not_mutated(self):
        legs = [(100, 0.1), (100, 0.2)]
        scaled(legs, 100)
        self.assertEqual(legs, [(100, 0.1), (100, 0.2)])


if __name__ == "__main__":
    unittest.main()
