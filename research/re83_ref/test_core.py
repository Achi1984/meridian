import itertools
import unittest

from core import weights


class WeightsTests(unittest.TestCase):
    def test_all_signal_combinations_keep_inactive_satellites_in_cash(self):
        for signals in itertools.product((False, True), repeat=3):
            with self.subTest(signals=signals):
                result = weights(signals)
                self.assertIsInstance(result, list)
                self.assertEqual(len(result), 3)
                for actual, signal in zip(result, signals):
                    self.assertAlmostEqual(actual, 1 / 3 if signal else 0.2)
                self.assertAlmostEqual(1 - sum(result), signals.count(False) * (0.4 / 3))

    def test_accepts_signal_iterables(self):
        self.assertEqual(weights(iter([True, False, True])), weights([True, False, True]))

    def test_rejects_wrong_number_of_signals(self):
        for signals in ([], [True, False], [True, False, True, False]):
            with self.subTest(signals=signals), self.assertRaises(ValueError):
                weights(signals)

    def test_rejects_non_boolean_signals(self):
        for signal in (0, 1, None, "true"):
            with self.subTest(signal=signal), self.assertRaises(TypeError):
                weights([True, False, signal])


if __name__ == "__main__":
    unittest.main()
