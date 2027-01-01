import unittest

from streak_ref import streak


class StreakTests(unittest.TestCase):
    def test_empty_and_nonnegative(self):
        for returns in ([], [0], [0.1, 0, 0.2]):
            with self.subTest(returns=returns):
                self.assertEqual(streak(returns), (0, 0))

    def test_compounded_loss_and_trailing_streak(self):
        count, loss = streak([0.1, -0.1, -0.2])
        self.assertEqual(count, 2)
        self.assertAlmostEqual(loss, 0.28)

    def test_zero_and_positive_returns_break_streaks(self):
        count, loss = streak([-0.1, 0, -0.1, 0.2, -0.1])
        self.assertEqual(count, 1)
        self.assertAlmostEqual(loss, 0.1)

    def test_longest_and_deepest_streaks_are_independent(self):
        count, loss = streak([-0.01, -0.01, -0.01, 0, -0.2, -0.3])
        self.assertEqual(count, 3)
        self.assertAlmostEqual(loss, 0.44)

    def test_total_loss_and_small_returns(self):
        self.assertEqual(streak([-1, -0.5]), (2, 1))
        count, loss = streak([-1e-18, -1e-18])
        self.assertEqual(count, 2)
        self.assertAlmostEqual(loss / 1e-18, 2)


if __name__ == "__main__":
    unittest.main()
