import itertools
import math
import unittest

from hmm_reference import filter_observations, synthetic_observations


def path_sum(observations):
    """Independent joint-path enumeration, without the forward recursion."""
    totals = [0.0, 0.0]
    for states in itertools.product((0, 1), repeat=len(observations)):
        probability = 0.5
        for index, (state, value) in enumerate(zip(states, observations)):
            if index:
                probability *= 0.95 if state == states[index - 1] else 0.05
            sigma = (0.01, 0.03)[state]
            probability *= math.exp(-value * value / (2 * sigma * sigma)) / (sigma * math.sqrt(2 * math.pi))
        totals[states[-1]] += probability
    evidence = sum(totals)
    return [total / evidence for total in totals], evidence


class HMMReferenceTests(unittest.TestCase):
    def test_exact_paths_and_predictive_loss_for_every_prefix(self):
        observations = [0.0, 0.004, -0.035, 0.012, 0.06, -0.001, 0.02, -0.03]
        rows = filter_observations(observations)
        previous_evidence = 1.0
        for index, row in enumerate(rows):
            posterior, evidence = path_sum(observations[:index + 1])
            for actual, expected in zip(row["posterior"], posterior):
                self.assertAlmostEqual(actual, expected, places=12)
            self.assertAlmostEqual(row["hmm_log_loss"], -math.log(evidence / previous_evidence), places=12)
            _, static_evidence = path_sum(observations[index:index + 1])
            self.assertAlmostEqual(row["static_log_loss"], -math.log(static_evidence), places=12)
            previous_evidence = evidence

    def test_first_observation_and_empty_input(self):
        self.assertEqual(filter_observations([]), [])
        row = filter_observations([0.0])[0]
        self.assertEqual(row["prior"], (0.5, 0.5))
        self.assertAlmostEqual(row["posterior"][0], 0.75)
        self.assertAlmostEqual(row["posterior"][1], 0.25)
        self.assertAlmostEqual(row["hmm_log_loss"], row["static_log_loss"])

    def test_prefixes_do_not_depend_on_future(self):
        observations = synthetic_observations(20)
        full = filter_observations(observations)
        for length in range(21):
            self.assertEqual(full[:length], filter_observations(observations[:length]))
            self.assertEqual(full[:length], filter_observations(observations[:length] + [0.3, -0.3])[:length])

    def test_unlikely_observations_remain_normalized(self):
        rows = filter_observations([1.0, -1.0, 0.0] * 10)
        self.assertAlmostEqual(rows[0]["posterior"][0], 0.0)
        self.assertAlmostEqual(rows[0]["posterior"][1], 1.0)
        for row in rows:
            self.assertAlmostEqual(sum(row["prior"]), 1.0)
            self.assertAlmostEqual(sum(row["posterior"]), 1.0)
            self.assertTrue(math.isfinite(row["hmm_log_loss"]))
            self.assertTrue(math.isfinite(row["static_log_loss"]))

    def test_invalid_values_rejected(self):
        for value in (float("nan"), float("inf"), -float("inf"), 1e308):
            with self.subTest(value=value), self.assertRaises(ValueError):
                filter_observations([value])

    def test_seeded_series_is_reproducible(self):
        self.assertEqual(synthetic_observations(), synthetic_observations())
        self.assertEqual(len(synthetic_observations()), 365)
        for actual, expected in zip(synthetic_observations(3), (
            0.010164958445096586, -0.016680852356277937, -0.012322215741426114
        )):
            self.assertAlmostEqual(actual, expected, places=14)


if __name__ == "__main__":
    unittest.main()
