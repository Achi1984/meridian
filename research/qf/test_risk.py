import json
import unittest

import numpy as np

from risk import _estimate, _simulate, _weeks, risk, weekly_risk


class RiskTests(unittest.TestCase):
    def test_validation(self):
        for net, cost in [([0]*41, [0]*41), ([0]*42, [0]*43),
                          ([np.nan]*42, [0]*42), ([0]*42, [-1]*42),
                          ([-1.01]*42, [0]*42), ([0]*42, [np.inf]*42)]:
            with self.assertRaises(ValueError):
                risk(net, cost)

    def test_posterior(self):
        x = np.array([.01, .02, -.01, .02])
        self.assertAlmostEqual(_estimate(x)["mean"], .005)
        self.assertAlmostEqual(_estimate(x)["p_positive"]
                               + _estimate(-x)["p_positive"], 1.)
        self.assertEqual(_estimate(np.zeros(4))["p_positive"], .5)

    def test_fixed_cost_and_tail(self):
        days = np.r_[np.repeat([0., .001, .002, .003, .004, .005,
                                .006, .007], 7), .009]
        report = risk(days, np.full_like(days, .01))
        json.dumps(report, allow_nan=False)
        self.assertEqual(report["removed_weeks_one_based"], [8, 7, 6, 5, 4])
        self.assertEqual(report["without_best_five"]["days"], 22)
        self.assertEqual(report["base"]["posterior"]["checkpoints"][0],
                         _estimate(_weeks(days[:28])))
        self.assertEqual(report["base"]["simulation"]["p_loss"], 0)
        stress = report["double_cost"]["simulation"]
        self.assertEqual(stress["p_loss"], 1)
        self.assertEqual(stress["p_drawdown_gt_20"], 1)
        self.assertEqual(stress["mean_longest_losing_streak"], 365)
        self.assertEqual(stress["p_ruin"], 0)

    def test_bankruptcy_absorbs(self):
        sim = _simulate(np.array([-1.]))
        self.assertEqual(sim["p_ruin"], 1)
        self.assertEqual(sim["mean_longest_losing_streak"], 1)
        self.assertEqual(sim["drawdown_p95"], 1)

    def test_aggregated_weeks(self):
        returns = np.linspace(.001, .01, 53)
        report = weekly_risk(returns, np.full(53, .02))
        self.assertEqual(report["base"]["weeks"], 53)
        self.assertEqual(report["base"]["simulation"]["weeks"], 52)
        self.assertEqual(report["without_best_five"]["weeks"], 48)
        self.assertAlmostEqual(report["without_best_five"]["posterior"]["empirical"],
                               returns[:48].mean())
        stress = report["double_cost"]["simulation"]
        self.assertEqual(stress["mean_longest_losing_streak"], 52)
        self.assertEqual(stress["p_loss"], 1)

    def test_repeatable(self):
        x = np.array([.01, -.012, .001])
        self.assertEqual(_simulate(x), _simulate(x))


if __name__ == "__main__":
    unittest.main()
