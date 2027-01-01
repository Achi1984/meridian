import unittest

from confirm_ref import confirm


class ConfirmTest(unittest.TestCase):
    def test_long_and_short_require_both_conditions(self):
        cases = (
            (1, 101, 60, True),
            (1, 101, 40, False),
            (1, 99, 60, False),
            (1, 99, 40, False),
            (-1, 99, 40, True),
            (-1, 99, 60, False),
            (-1, 101, 40, False),
            (-1, 101, 60, False),
        )
        for side, price, buy, expected in cases:
            with self.subTest(side=side, price=price, buy=buy):
                self.assertIs(confirm(side, 100, price, 100, buy), expected)

    def test_strict_boundaries_and_extreme_volumes(self):
        for side in (-1, 1):
            with self.subTest(side=side):
                self.assertFalse(confirm(side, 100, 100, 100, 100 if side == 1 else 0))
                self.assertFalse(confirm(side, 100, 100 + side, 100, 50))
                self.assertTrue(confirm(side, 100, 100 + side, 100, 100 if side == 1 else 0))
        self.assertTrue(confirm(1, 100, 101, 1e308, 1e308))
        self.assertTrue(confirm(-1, 100, 99, 1e308, 0))
        self.assertFalse(confirm(1, 100, 101, 10**400, 1.0))
        self.assertTrue(confirm(-1, 100, 99, 10**400, 1.0))

    def test_invalid_inputs(self):
        valid = [1, 100, 101, 100, 60]
        for index, bad_values in enumerate((
            (0, 2, -2, True),
            (0, -1, float("nan"), float("inf"), True),
            (0, -1, float("nan"), float("inf"), True),
            (0, -1, float("nan"), float("inf"), True),
            (-1, 101, float("nan"), float("inf"), True),
        )):
            for bad in bad_values:
                args = valid.copy()
                args[index] = bad
                with self.subTest(index=index, bad=bad):
                    with self.assertRaises(ValueError):
                        confirm(*args)


if __name__ == "__main__":
    unittest.main()
