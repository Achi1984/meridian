import unittest

from stress_ref import stress


class StressTests(unittest.TestCase):
    def test_long_and_short_with_maker_and_taker(self):
        cases = [
            (1, 120, 0.5, True, 199.54),
            (1, 120, 0.5, False, 197.74),
            (-1, 80, -0.5, True, 190.86),
            (-1, 80, -0.5, False, 189.06),
        ]
        for side, exit_price, funding, maker, expected in cases:
            with self.subTest(side=side, maker=maker):
                self.assertAlmostEqual(
                    stress(side, 100, exit_price, funding, 1000, maker), expected
                )

    def test_funding_is_signed_and_not_stressed(self):
        for side in (-1, 1):
            with self.subTest(side=side):
                without = stress(side, 100, 100, 0, 1000, False)
                self.assertAlmostEqual(stress(side, 100, 100, 0.5, 1000, False) - without, 5)
                self.assertAlmostEqual(stress(side, 100, 100, -0.5, 1000, False) - without, -5)

    def test_zero_and_scaled_size(self):
        value = stress(1, 100, 120, 0.5, 1000, True)
        self.assertEqual(stress(1, 100, 120, 0.5, 0, True), 0)
        self.assertAlmostEqual(stress(1, 100, 120, 0.5, 2000, True), 2 * value)


if __name__ == "__main__":
    unittest.main()
