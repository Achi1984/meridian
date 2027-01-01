import math
import unittest

from vol_ref import size


class VolatilitySizeTest(unittest.TestCase):
    def test_constant_closes(self):
        self.assertEqual(size([100] * 49), 100)

    def test_population_standard_deviation(self):
        closes = [100 if i % 2 == 0 else 110 for i in range(49)]
        self.assertAlmostEqual(size(closes), 110 / 21)

    def test_final_close_contributes(self):
        self.assertAlmostEqual(size([100] * 48 + [110]), 240 / math.sqrt(47))

    def test_cap(self):
        self.assertEqual(size([100 if i % 2 == 0 else 100.4 for i in range(49)]), 100)
        self.assertLess(size([100 if i % 2 == 0 else 101 for i in range(49)]), 100)

    def test_invalid_closes(self):
        for closes in (
            [100] * 48,
            [100] * 50,
            [100] * 48 + [0],
            [100] * 48 + [-1],
            [100] * 48 + [math.nan],
            [100] * 48 + [math.inf],
            [1e-308, 1e308] + [100] * 47,
        ):
            with self.subTest(closes=closes), self.assertRaises(ValueError):
                size(closes)


if __name__ == "__main__":
    unittest.main()
