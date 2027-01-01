import unittest

from phase_ref import phase


class PhaseTests(unittest.TestCase):
    def test_requires_200_prior_daily_opens(self):
        history = [(timestamp, 10.0) for timestamp in range(199)]

        self.assertIsNone(phase(history, 199))

    def test_signal_timestamp_is_excluded(self):
        history = [(timestamp, 10.0) for timestamp in range(200)]
        history.extend([(200, 11.0), (201, 1000.0)])

        self.assertFalse(phase(history, 200))

    def test_uses_only_the_latest_200_prior_opens(self):
        history = [(0, 0.0)]
        history.extend((timestamp, 10.0) for timestamp in range(1, 201))

        self.assertFalse(phase(history, 201))

    def test_compares_latest_open_to_the_200_open_mean(self):
        above_mean = [(timestamp, 10.0) for timestamp in range(199)]
        above_mean.append((199, 11.0))
        equal_to_mean = [(timestamp, 10.0) for timestamp in range(200)]

        self.assertTrue(phase(above_mean, 200))
        self.assertFalse(phase(equal_to_mean, 200))


if __name__ == "__main__":
    unittest.main()
