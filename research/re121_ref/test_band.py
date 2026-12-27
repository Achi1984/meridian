import unittest

from research.re121_ref.band import decide


class BandDecisionTests(unittest.TestCase):
    def test_start_and_every_quota_change_trigger(self):
        quotas = (0.25, 0.5, 0.75, 1)
        for target in quotas:
            weights = [target / 3] * 3
            with self.subTest(previous=None, target=target):
                self.assertTrue(decide(None, target, weights))
            for previous in quotas:
                with self.subTest(previous=previous, target=target):
                    self.assertEqual(decide(previous, target, weights), previous != target)

    def test_deviations_on_both_sides_of_band_for_each_etf(self):
        for target in (0.25, 0.5, 0.75, 1):
            for index in range(3):
                for direction in (-1, 1):
                    for deviation, expected in (
                        (0.049, False),
                        (0.05 - 2e-12, False),
                        (0.05 - 0.5e-12, True),
                        (0.05, True),
                        (0.051, True),
                    ):
                        weights = [target / 3 - direction * deviation / 2] * 3
                        weights[index] = target / 3 + direction * deviation
                        with self.subTest(
                            target=target, index=index, direction=direction, deviation=deviation
                        ):
                            self.assertEqual(decide(target, target, weights), expected)


if __name__ == "__main__":
    unittest.main()
