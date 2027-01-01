import unittest

from feature import flags


class TestFlags(unittest.TestCase):
    def test_long_and_short_thresholds(self):
        for side, close, expected in (
            (1, 105, True), (1, 104, False), (1, 95, False),
            (-1, 95, True), (-1, 96, False), (-1, 105, False),
        ):
            with self.subTest(side=side, close=close):
                result = flags(side, close, 100, 10, 20, 20)
                self.assertEqual(result, (expected, True))
                self.assertTrue(all(type(flag) is bool for flag in result))

    def test_volume_is_independent(self):
        self.assertEqual(flags(1, 105, 100, 10, 19, 20), (True, False))
        self.assertEqual(flags(1, 104, 100, 10, 21, 20), (False, True))
        self.assertEqual(flags(-1, 96, 100, 10, 19, 20), (False, False))

    def test_invalid_side(self):
        for side in (0, 2, -2, True, False, None, 1+0j, float('nan'), float('inf')):
            with self.subTest(side=side), self.assertRaises(ValueError):
                flags(side, 100, 100, 10, 20, 20)

    def test_invalid_values(self):
        for index in range(1, 6):
            for value in (0, -1, float('nan'), float('inf'), -float('inf'),
                          True, False, None, '1'):
                args = [1, 100, 100, 10, 20, 20]
                args[index] = value
                with self.subTest(index=index, value=value), self.assertRaises(ValueError):
                    flags(*args)
