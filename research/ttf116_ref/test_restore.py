import math
import unittest

from restore import restore


class RestoreTests(unittest.TestCase):
    def test_includes_proportional_purchase_fee(self):
        self.assertAlmostEqual(restore(101, 10, 100), 10)

    def test_zero_fee_and_zero_cash(self):
        self.assertEqual(restore(10, 2, 0), 5)
        self.assertEqual(restore(0, 2, 100), 0)

    def test_rejects_negative_values(self):
        for args in ((-1, 1, 0), (1, 0, 0), (1, -1, 0), (1, 1, -1)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                restore(*args)

    def test_rejects_nonfinite_values(self):
        for value in (math.nan, math.inf, -math.inf):
            for index in range(3):
                args = [1, 1, 0]
                args[index] = value
                with self.subTest(args=args), self.assertRaises(ValueError):
                    restore(*args)

    def test_rejects_non_numeric_values_and_boolean(self):
        for value in (None, "1", True):
            with self.subTest(value=value), self.assertRaises(ValueError):
                restore(value, 1, 0)

    def test_rejects_unrepresentable_quantity(self):
        with self.assertRaises(ValueError):
            restore(1e308, 1e-308, 0)


if __name__ == "__main__":
    unittest.main()
