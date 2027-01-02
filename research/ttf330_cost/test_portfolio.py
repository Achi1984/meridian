import math
import unittest

from portfolio import rebalance, simulate


class PortfolioCostTests(unittest.TestCase):
    def test_initial_purchase_exact_post_cost_weights_and_cash(self):
        trade = rebalance((0, 0), 1000, (0.25, 0.25), 0.0007)
        equity = 1000 / (1 + 0.0007 * 0.5)
        self.assertAlmostEqual(trade.equity, equity)
        self.assertAlmostEqual(trade.positions[0], equity * 0.25)
        self.assertAlmostEqual(trade.positions[1], equity * 0.25)
        self.assertAlmostEqual(trade.cash, equity * 0.5)
        self.assertAlmostEqual(trade.turnover, equity * 0.5)
        self.assertAlmostEqual(trade.fee, trade.turnover * 0.0007)
        self.assertAlmostEqual(trade.equity + trade.fee, 1000)

    def test_drift_then_rebalance_charges_both_sides_and_exit(self):
        result = simulate(((1, 0), (0, 0)), ((0.5, 0.5), (0.5, 0.5)), 0.1, 110)
        first, second = result.weeks
        self.assertAlmostEqual(first.rebalance.equity, 100)
        self.assertAlmostEqual(first.end_positions[0], 100)
        self.assertAlmostEqual(first.end_positions[1], 50)
        self.assertAlmostEqual(second.rebalance.equity, 145)
        self.assertAlmostEqual(second.rebalance.positions[0], 72.5)
        self.assertAlmostEqual(second.rebalance.positions[1], 72.5)
        self.assertAlmostEqual(second.rebalance.turnover, 50)
        self.assertAlmostEqual(second.rebalance.fee, 5)
        self.assertAlmostEqual(result.terminal_turnover, 145)
        self.assertAlmostEqual(result.terminal_fee, 14.5)
        self.assertAlmostEqual(result.final_cash, 130.5)

    def test_full_rotation_uses_post_fee_targets(self):
        trade = rebalance((100, 0), 0, (0, 1), 0.0021)
        expected = 100 * (1 - 0.0021) / (1 + 0.0021)
        self.assertAlmostEqual(trade.equity, expected)
        self.assertAlmostEqual(trade.positions[1], expected)
        self.assertAlmostEqual(trade.turnover, 100 + expected)
        self.assertAlmostEqual(trade.equity + trade.fee, 100)
        self.assertEqual(trade.cash, 0)

    def test_zero_return_conservation_with_changing_cash_weights(self):
        for fee_rate in (0.0007, 0.0021):
            with self.subTest(fee_rate=fee_rate):
                result = simulate(
                    ((0, 0), (0, 0), (0, 0)),
                    ((0.4, 0.4), (0.1, 0.7), (0.3, 0.2)),
                    fee_rate,
                    1000,
                )
                fees = sum(week.rebalance.fee for week in result.weeks)
                self.assertAlmostEqual(result.final_cash, 1000 - fees - result.terminal_fee)
                for week in result.weeks:
                    trade = week.rebalance
                    self.assertAlmostEqual(sum(trade.positions) + trade.cash, trade.equity)
                    self.assertAlmostEqual(trade.fee, fee_rate * trade.turnover)

    def test_no_trades_cash_zero_cost_and_empty_period(self):
        trade = rebalance((20, 30), 50, (0.2, 0.3), 0.0021)
        self.assertAlmostEqual(trade.turnover, 0)
        self.assertAlmostEqual(trade.fee, 0)
        result = simulate(((0, 0),), ((0, 0),), 0.0021, 100)
        self.assertEqual(result.final_cash, 100)
        self.assertEqual(result.terminal_fee, 0)
        self.assertEqual(simulate((), (), 0.0021, 100).final_cash, 100)
        self.assertEqual(simulate(((1,),), ((1,),), 0, 100).final_cash, 200)

    def test_total_loss_then_recovery_attempt_stays_zero(self):
        result = simulate(((-1,), (1,)), ((1,), (1,)), 0.0007, 100)
        self.assertEqual(result.weeks[0].end_equity, 0)
        self.assertEqual(result.weeks[1].rebalance.equity, 0)
        self.assertEqual(result.final_cash, 0)

    def test_invalid_inputs_rejected(self):
        for positions, cash, weights, fee in [
            ((-1,), 1, (1,), 0), ((1,), -1, (1,), 0),
            ((1,), 0, (-0.1,), 0), ((1,), 0, (1.01,), 0),
            ((1,), 0, (), 0), ((1,), 0, (1,), 1),
            ((1,), 0, (1,), -0.1), ((math.nan,), 0, (1,), 0),
            ((1,), math.inf, (1,), 0), ((1,), 0, (math.nan,), 0),
        ]:
            with self.subTest(positions=positions, cash=cash, weights=weights, fee=fee):
                with self.assertRaises(ValueError):
                    rebalance(positions, cash, weights, fee)
        for returns, weights in [
            (((0,),), ()), (((0,),), ((1, 0),)),
            (((-1.01,),), ((1,),)), (((math.inf,),), ((1,),)),
            (((0,), (0, 0)), ((1,), (0.5, 0.5))),
        ]:
            with self.subTest(returns=returns, weights=weights):
                with self.assertRaises(ValueError):
                    simulate(returns, weights, 0)


if __name__ == "__main__":
    unittest.main()
