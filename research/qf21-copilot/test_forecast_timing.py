import math
import unittest

from forecast import HIGH_SIGMA, LOW_SIGMA, WARMUP, hmm_forecasts, rms20_forecasts


def normal_density(value, sigma):
    return math.exp(-0.5 * (value / sigma) ** 2) / (sigma * math.sqrt(2 * math.pi))


class ForecastTimingTests(unittest.TestCase):
    def test_rms20_uses_inclusive_two_percent_cutoff(self):
        for value, expected_sigma in (
                (0.0199, LOW_SIGMA),
                (0.02, HIGH_SIGMA),
                (0.0201, HIGH_SIGMA)):
            result = rms20_forecasts([value] * WARMUP + [0.0])[0]
            self.assertEqual(result["index"], WARMUP)
            self.assertEqual(result["sigma"], expected_sigma)
            self.assertAlmostEqual(result["rms20"], value)

    def test_rms20_forecast_excludes_the_return_it_scores(self):
        result = rms20_forecasts([0.01] * WARMUP + [0.10, 0.0])
        first, second = result
        self.assertEqual(first["index"], WARMUP)
        self.assertEqual(first["sigma"], LOW_SIGMA)
        self.assertEqual(second["index"], WARMUP + 1)
        self.assertEqual(second["sigma"], HIGH_SIGMA)
        self.assertAlmostEqual(
            first["selected_nll"],
            -math.log(normal_density(0.10, LOW_SIGMA)),
        )
        expected_mixture_nll = -math.log(
            0.5 * normal_density(0.10, LOW_SIGMA)
            + 0.5 * normal_density(0.10, HIGH_SIGMA)
        )
        self.assertAlmostEqual(first["mixture_nll"], expected_mixture_nll)

    def test_hmm_scores_prior_then_uses_observation_for_next_prior(self):
        warmup = [0.0] * WARMUP
        expected_prior = 0.5
        for observed in warmup:
            low_likelihood = (1 - expected_prior) * normal_density(observed, LOW_SIGMA)
            high_likelihood = expected_prior * normal_density(observed, HIGH_SIGMA)
            posterior = high_likelihood / (low_likelihood + high_likelihood)
            expected_prior = 0.05 + 0.90 * posterior

        quiet = hmm_forecasts(warmup + [0.0])
        shocked = hmm_forecasts(warmup + [0.08])
        self.assertEqual(len(quiet), 1)
        self.assertEqual(quiet[0]["index"], WARMUP)
        self.assertAlmostEqual(quiet[0]["prior_high"], expected_prior)
        self.assertAlmostEqual(shocked[0]["prior_high"], expected_prior)
        self.assertNotEqual(quiet[0]["filtered_high"], shocked[0]["filtered_high"])

        expected_density = (
            (1 - expected_prior) * normal_density(0.0, LOW_SIGMA)
            + expected_prior * normal_density(0.0, HIGH_SIGMA)
        )
        self.assertAlmostEqual(quiet[0]["nll"], -math.log(expected_density))

    def test_only_first_sixty_returns_are_warmup(self):
        for forecasts in (hmm_forecasts([0.0] * (WARMUP + 1)),
                          rms20_forecasts([0.0] * (WARMUP + 1))):
            self.assertEqual([row["index"] for row in forecasts], [WARMUP])

    def test_invalid_or_short_returns_are_rejected(self):
        for returns in ([], [0.0] * WARMUP, [float("nan")] * (WARMUP + 1),
                        [-1.0] * (WARMUP + 1)):
            with self.assertRaises(ValueError):
                hmm_forecasts(returns)
        for returns in ([0.01] * WARMUP, [float("inf")] * (WARMUP + 1)):
            with self.assertRaises(ValueError):
                rms20_forecasts(returns)


if __name__ == "__main__":
    unittest.main()
