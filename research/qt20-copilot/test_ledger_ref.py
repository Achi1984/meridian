import unittest

from ledger_ref import stats


class TestStats(unittest.TestCase):
    def test_mixed_trades(self):
        nets = [100.0, -200.0, -100.0, 0.0, -50.0, 300.0, -30.0]
        total, without_top_three, streak, drawdown = stats(nets)
        self.assertEqual((total, without_top_three, streak), (20.0, -380.0, 2))
        self.assertAlmostEqual(drawdown, 350.0 / 1100.0)
        self.assertEqual(nets, [100.0, -200.0, -100.0, 0.0, -50.0, 300.0, -30.0])

    def test_initial_capital_is_a_peak(self):
        total, without_top_three, streak, drawdown = stats([-100.0])
        self.assertEqual((total, without_top_three, streak), (-100.0, 0, 1))
        self.assertAlmostEqual(drawdown, 0.1)

    def test_new_peak_and_recovery(self):
        self.assertAlmostEqual(stats([100.0, -55.0, 155.0, -120.0])[3], 0.1)
        self.assertEqual(stats([1.0, 2.0, 3.0]), (6.0, 0, 0, 0.0))

    def test_negative_equity_and_negative_top_trades(self):
        total, without_top_three, streak, drawdown = stats([-500.0, -600.0, -1.0, -2.0])
        self.assertEqual((total, without_top_three, streak), (-1103.0, -600.0, 4))
        self.assertAlmostEqual(drawdown, 1.103)

    def test_zero_and_profit_end_loss_streaks(self):
        self.assertEqual(stats([-1.0, 0.0, -1.0, -1.0, 1.0, -1.0])[2], 2)


if __name__ == "__main__":
    unittest.main()
