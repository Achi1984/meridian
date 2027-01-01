import math
import os
import sys
import unittest
from statistics import NormalDist

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import reference as ref  # noqa: E402

R = [0.02, -0.01, 0.015, 0.005, -0.02, 0.03, 0.0, 0.01]


class DsrTest(unittest.TestCase):
    def test_moments_hand_calculated(self):
        # [1,2,3,4]: Mittel 2.5, m2 = 1.25, m4 = 2.5625
        mean, std, skew, kurt = ref._moments([1, 2, 3, 4])
        self.assertAlmostEqual(mean, 2.5)
        self.assertAlmostEqual(std, math.sqrt(5 / 3))
        self.assertAlmostEqual(skew, 0.0)
        self.assertAlmostEqual(kurt, 2.5625 / 1.25**2)

    def test_skew_sign(self):
        self.assertGreater(ref._moments([0, 0, 0, 0, 10])[2], 0)

    def test_expected_max_known_value(self):
        g = ref.EULER_GAMMA
        nd = NormalDist()
        want = 0.1 * ((1 - g) * nd.inv_cdf(0.99) + g * nd.inv_cdf(1 - 1 / (100 * math.e)))
        self.assertAlmostEqual(ref.expected_max_sharpe(100, 0.01), want)
        self.assertAlmostEqual(ref.expected_max_sharpe(100, 0.01), 0.2531, places=3)

    def test_single_trial_no_deflation(self):
        self.assertEqual(ref.expected_max_sharpe(1, 0.5), 0.0)

    def test_one_trial_equals_psr_zero(self):
        mean, std, skew, kurt = ref._moments(R)
        sr = mean / std
        z = sr * math.sqrt(len(R) - 1) / math.sqrt(1 - skew * sr + (kurt - 1) / 4 * sr**2)
        self.assertAlmostEqual(ref.dsr(R, 1, 0.0), NormalDist().cdf(z))

    def test_more_trials_lower_dsr(self):
        self.assertGreater(ref.dsr(R, 1, 0.01), ref.dsr(R, 10, 0.01))
        self.assertGreater(ref.dsr(R, 10, 0.01), ref.dsr(R, 1000, 0.01))

    def test_more_variance_lower_dsr(self):
        self.assertGreater(ref.dsr(R, 10, 0.001), ref.dsr(R, 10, 0.1))

    def test_scale_invariant(self):
        self.assertAlmostEqual(ref.dsr(R, 5, 0.02), ref.dsr([x * 3 for x in R], 5, 0.02))

    def test_negative_sharpe_below_half(self):
        self.assertLess(ref.dsr([-x for x in R], 1, 0.0), 0.5)

    def test_range(self):
        self.assertTrue(0.0 <= ref.dsr(R, 50, 0.05) <= 1.0)

    def test_invalid_inputs(self):
        for args in (([0.1, 0.2], 1, 0), (R, 0, 0.1), (R, 2.5, 0.1), (R, 2, -1),
                     ([0.01] * 5, 2, 0.1), (R[:-1] + [float("nan")], 2, 0.1)):
            with self.assertRaises(ValueError):
                ref.dsr(*args)


if __name__ == "__main__":
    unittest.main()
