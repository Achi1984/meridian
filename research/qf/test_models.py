import json
import unittest

import numpy as np

from models import models


class TestModels(unittest.TestCase):
    def setUp(self):
        self.m = np.random.default_rng(3261).normal(0, .02, 180)

    def test_exact_factor_and_gate(self):
        r = models(self.m * 2, self.m)
        json.dumps(r, allow_nan=False)
        self.assertAlmostEqual(r["qf16_correlation_60d"], 1.)
        self.assertAlmostEqual(r["qf17_attribution"]["prior_beta"], 2.)
        self.assertIsNone(r["qf17_attribution"]["z"])
        self.assertIsNone(r["qf18_joint"])
        self.assertAlmostEqual(r["qf13_residual_20d"]["rolling"], 0.)
        self.assertAlmostEqual(r["qf12_attribution_mse"]["kalman"], 0.)
        for flags, ready in [(("kalman",), False), (("kalman", "garch"), True)]:
            out = models(self.m, self.m, independently_approved=flags)
            self.assertEqual(out["qf18_joint"] is not None, ready)

    def test_shock_is_scored_before_update(self):
        a = np.full(121, .02)
        a[-1] = .20
        r = models(a, self.m[:121])
        quiet = models(np.full(121, .02), self.m[:121])
        for err in r["qf10_variance_mse"].values():
            self.assertAlmostEqual(err, (.20**2 - .02**2)**2 / 61, places=14)
        self.assertAlmostEqual(r["qf11_next_fraction"]["garch"],
                               .01 / np.sqrt(.95 * .02**2 + .05 * .2**2))
        self.assertEqual(r["qf17_attribution"]["prior_beta"],
                         quiet["qf17_attribution"]["prior_beta"])
        for method in ("kalman", "rolling"):
            self.assertAlmostEqual(r["qf13_residual_20d"][method] -
                                   quiet["qf13_residual_20d"][method], .18)

    def test_lag_and_flat(self):
        lag = np.r_[0., self.m[:-1]]
        self.assertAlmostEqual(models(lag, self.m)["qf14_market_leads_1d"], 1.)
        self.assertAlmostEqual(models(self.m, lag)["qf15_asset_leads_1d"], 1.)
        r = models(self.m * 0, self.m)
        self.assertIsNone(r["qf16_correlation_60d"])
        self.assertEqual(r["qf11_next_fraction"]["garch"], 1.)

    def test_bad_inputs(self):
        for m in (self.m[:-1], self.m * 0, np.full(180, np.nan), self.m[:, None],
                  np.full(180, -1.)):
            with self.assertRaises(ValueError):
                models(self.m, m)
        with self.assertRaises(ValueError):
            models(self.m[:120], self.m[:120])
