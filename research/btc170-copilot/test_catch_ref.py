import unittest
from decimal import Decimal, Inexact, localcontext
from fractions import Fraction
from random import Random

from catch_ref import _sum_sign, catchup


class TestCatchup(unittest.TestCase):
    def test_price_boundaries(self):
        previous = [1] * 60
        for close, expected in [
            ("100", False),
            ("99.99", False),
            ("100.0001", True),
            ("100.07", True),
            ("100.07000000000000000000000000001", False),
        ]:
            with self.subTest(close=close):
                self.assertEqual(catchup("100", close, 1, previous), expected)

    def test_volume_median_and_zero(self):
        previous = [4] * 30 + [2] * 30
        self.assertTrue(catchup(100, 100.07, 3, previous))
        self.assertFalse(catchup(100, 100.07, "2.999", previous))
        self.assertFalse(catchup(100, 100.07, 0, [0] * 60))
        self.assertTrue(catchup(100, 100.07, "0.001", [0] * 60))
        self.assertEqual(previous, [4] * 30 + [2] * 30)

    def test_exact_independent_of_decimal_context(self):
        with localcontext() as context:
            context.prec = 3
            context.traps[Inexact] = True
            self.assertTrue(catchup("1", "1.0007", "1.00000000000000000001",
                                    ["1"] * 30 + ["1.00000000000000000002"] * 30))
            self.assertFalse(catchup("1", "1.00070000000000000001", 1, [1] * 60))

    def test_extreme_exponents(self):
        tiny = "1e-999999999"
        huge = "1e999999999"
        self.assertTrue(catchup(tiny, "1.0007e-999999999", 1, [1] * 60))
        self.assertFalse(catchup(huge, "1.0008e999999999", 1, [1] * 60))
        self.assertFalse(catchup(1, "1.0007", tiny, [1] * 60))
        self.assertTrue(catchup(1, "1.0007", huge, [tiny] * 30 + [huge] * 30))
        self.assertFalse(catchup(1, "1.0007", "5e999999998",
                                 [tiny] * 30 + [huge] * 30))

    def test_large_integers(self):
        opening = 10 ** 5000
        self.assertTrue(catchup(opening, opening + 1, 1, [1] * 60))
        self.assertFalse(catchup(opening, opening * 10008 // 10000, 1, [1] * 60))

    def test_sparse_sum_against_fractions(self):
        random = Random(3646)
        for _ in range(1000):
            terms = [
                (Decimal((0, tuple(map(int, str(random.randrange(10**12)))),
                          random.randrange(-30, 31))), random.randrange(-10007, 10008))
                for _ in range(3)
            ]
            expected = sum((Fraction(value) * factor for value, factor in terms), Fraction())
            self.assertEqual(_sum_sign(terms), (expected > 0) - (expected < 0))

    def test_invalid_inputs(self):
        for bad in (0, -1, "NaN", "sNaN", "Infinity", "-Infinity", None, "bad"):
            for index in (0, 1):
                args = [100, 100.01, 1, [1] * 60]
                args[index] = bad
                with self.subTest(index=index, bad=bad), self.assertRaises(ValueError):
                    catchup(*args)

        for bad in (-1, "NaN", "sNaN", "Infinity", "-Infinity", None, "bad"):
            for index in (2, 3):
                args = [100, 100, 1, [1] * 60]
                if index == 2:
                    args[index] = bad
                else:
                    args[index][-1] = bad
                with self.subTest(index=index, bad=bad), self.assertRaises(ValueError):
                    catchup(*args)

    def test_requires_sixty_volumes(self):
        for history in ([], [1] * 59, [1] * 61, None, tuple([1] * 60)):
            with self.subTest(history=history), self.assertRaises(ValueError):
                catchup(100, 100.01, 1, history)


if __name__ == "__main__":
    unittest.main()
