import unittest

from phase_ref import phase


class PhaseTest(unittest.TestCase):
    def test_up_and_down_for_both_sides(self):
        rising = list(range(1, 201))
        falling = list(range(200, 0, -1))
        self.assertEqual(phase(rising, 1), (True, True))
        self.assertEqual(phase(rising, -1), (True, False))
        self.assertEqual(phase(falling, 1), (False, False))
        self.assertEqual(phase(falling, -1), (False, True))

    def test_equal_values_are_not_greater(self):
        for side in (-1, 1):
            self.assertEqual(phase([100] * 200, side), (False, False))

    def test_mean_includes_the_last_open_and_all_earlier_opens(self):
        opens = [100] * 200
        opens[0] = 299
        opens[-1] = 101
        self.assertEqual(phase(opens, 1), (False, True))
        opens[0] = 298
        self.assertEqual(phase(opens, 1), (True, True))

    def test_direction_uses_open_exactly_twenty_days_before_last(self):
        opens = [100] * 200
        opens[-22] = 90
        opens[-21] = 110
        opens[-20] = 90
        opens[-1] = 100
        self.assertEqual(phase(opens, 1), (True, False))
        self.assertEqual(phase(opens, -1), (True, True))


if __name__ == "__main__":
    unittest.main()
