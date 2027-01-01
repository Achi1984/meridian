import unittest

from leg_ref import settle


class SettleTest(unittest.TestCase):
    def test_exit_pnl_with_fees_and_funding_for_both_sides(self):
        self.assertAlmostEqual(settle(1, 2, .001, 100, 110, [99, 109], [1, 2]), .1558)
        self.assertAlmostEqual(settle(-1, 2, .001, 100, 90, [101, 91], [1, 2]), .2362)

    def test_earlier_mark_liquidates_despite_recovery(self):
        self.assertEqual(settle(1, 2, 0, 100, 100, [45, 100], [0, 0]), -1.0)
        self.assertEqual(settle(-1, 2, 0, 100, 100, [155, 100], [0, 0]), -1.0)

    def test_each_mark_uses_its_own_cumulative_funding(self):
        self.assertEqual(settle(1, 2, 0, 100, 100, [80, 100], [30, 0]), -1.0)
        self.assertAlmostEqual(settle(1, 2, 0, 100, 100, [80, 100], [0, 10]), -.2)

    def test_execution_is_checked_with_last_funding(self):
        self.assertEqual(settle(1, 5, 0, 100, 89, [100], [10]), -1.0)
        self.assertEqual(settle(-1, 5, 0, 100, 121, [100], [0]), -1.0)

    def test_maintenance_boundary_is_inclusive(self):
        self.assertEqual(settle(1, 100, .0025, 100, 100, [100], [0]), -1.0)
        self.assertAlmostEqual(settle(1, 100, .00249, 100, 100, [100], [0]), -.498)

    def test_missing_or_unpaired_marks_and_funding_are_rejected(self):
        for marks, carry in (([], []), ([100], []), ([], [0]), ([100], [0, 0])):
            with self.subTest(marks=marks, carry=carry):
                with self.assertRaises(ValueError):
                    settle(1, 2, 0, 100, 100, marks, carry)

    def test_nonfinite_inputs_are_rejected(self):
        args = [1, 2, 0, 100, 100, [100, 100], [0, 0]]
        for index in range(7):
            for value in (float("nan"), float("inf"), float("-inf")):
                invalid = args.copy()
                invalid[index] = [100, value] if index == 5 else [0, value] if index == 6 else value
                with self.subTest(index=index, value=value):
                    with self.assertRaises(ValueError):
                        settle(*invalid)


if __name__ == "__main__":
    unittest.main()
