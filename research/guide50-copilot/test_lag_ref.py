import unittest

from lag_ref import delayed


class TestDelayed(unittest.TestCase):
    def test_long_and_short(self):
        for side, btc1, alt1, expected in (
            (1, 120, 110, True),
            (-1, 80, 90, True),
            (1, 120, 100, True),
            (-1, 80, 100, True),
            (1, 120, 120, False),
            (-1, 80, 80, False),
            (1, 120, 130, False),
            (-1, 80, 70, False),
            (1, 120, 90, False),
            (-1, 80, 110, False),
            (1, 100, 100, False),
            (-1, 100, 100, False),
            (1, 80, 100, False),
            (-1, 120, 100, False),
        ):
            with self.subTest(side=side, btc1=btc1, alt1=alt1):
                self.assertIs(delayed(side, 100, btc1, 100, alt1), expected)

    def test_different_starting_prices(self):
        self.assertTrue(delayed(1, 200, 250, 40, 45))
        self.assertTrue(delayed(-1, 200, 150, 40, 35))
        self.assertFalse(delayed(1, 200, 250, 40, 50))
        self.assertFalse(delayed(-1, 200, 150, 40, 30))

    def test_invalid_inputs(self):
        for side in (-2, 0, 2):
            self.assertFalse(delayed(side, 100, 120, 100, 110))
        for invalid in (0, -1, float("inf"), float("-inf"), float("nan")):
            for index in range(4):
                prices = [100, 120, 100, 110]
                prices[index] = invalid
                with self.subTest(invalid=invalid, index=index):
                    self.assertFalse(delayed(1, *prices))
