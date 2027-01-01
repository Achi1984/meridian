import math
import unittest

from lag_ref import flags


class FlagsTest(unittest.TestCase):
    def test_minimum_history(self):
        self.assertEqual(flags([]), (None, None))
        self.assertEqual(flags([1.0] * 199), (None, None))
        self.assertEqual(flags([1.0] * 199 + [2.0]), (True, None))
        self.assertEqual(flags([1.0] * 201), (False, False))

    def test_phases_use_their_own_last_open(self):
        self.assertEqual(flags([1.0] * 200 + [3.0]), (True, False))
        self.assertEqual(flags([1.0] * 199 + [3.0, 1.0]), (False, True))

    def test_older_history_is_not_in_the_windows(self):
        opens = [1000.0] + [1.0] * 200 + [2.0]
        original = opens.copy()
        self.assertEqual(flags(opens), (True, False))
        self.assertEqual(opens, original)

    def test_strict_comparison_without_overflow_or_rounding_away_difference(self):
        self.assertEqual(flags([1e308] * 201), (False, False))
        higher = math.nextafter(1.0, math.inf)
        self.assertEqual(flags([higher] + [1.0] * 199), (False, None))
        self.assertEqual(flags([1.0] * 199 + [higher]), (True, None))


if __name__ == "__main__":
    unittest.main()
