import math
import unittest

from target import target


class TargetTests(unittest.TestCase):
    def test_requires_64_closes(self):
        self.assertIsNone(target([100.0] * 63))
        self.assertIsNone(target([0.0] * 63))
        self.assertEqual(target([100.0] * 64), 1.0)

    def test_zero_volatility_returns_full_weight(self):
        self.assertEqual(target([42.0] * 64), 1.0)

    def test_uses_sample_stddev_of_simple_returns_and_caps_weight(self):
        returns = [0.01 if index % 2 == 0 else -0.01 for index in range(63)]
        closes = [100.0]
        for value in returns:
            closes.append(closes[-1] * (1 + value))

        realized_returns = [
            current / previous - 1 for previous, current in zip(closes, closes[1:])
        ]
        mean = sum(realized_returns) / len(realized_returns)
        sample_stddev = math.sqrt(
            sum((value - mean) ** 2 for value in realized_returns)
            / (len(realized_returns) - 1)
        )
        annualized_volatility = sample_stddev * math.sqrt(252)
        expected = min(1.0, 0.05 / annualized_volatility)
        self.assertAlmostEqual(target(closes), expected)
        self.assertLess(expected, 1.0)

    def test_caps_nonzero_low_volatility_at_full_weight(self):
        closes = [100.0]
        for index in range(63):
            closes.append(closes[-1] * (1.00001 if index % 2 == 0 else 0.99999))
        self.assertEqual(target(closes), 1.0)

    def test_uses_only_the_latest_64_closes(self):
        recent = [100.0]
        for index in range(63):
            recent.append(recent[-1] * (1.01 if index % 2 else 0.99))
        self.assertAlmostEqual(target([1000000.0] + recent), target(recent))
        self.assertEqual(target([0.0] + [100.0] * 64), 1.0)

    def test_rejects_invalid_closes(self):
        for closes in (
            [100.0] * 63 + [0.0],
            [100.0] * 63 + [-1.0],
            [100.0] * 63 + [float("nan")],
            [100.0] * 63 + [float("inf")],
            [100.0] * 63 + [True],
            [100.0] * 63 + ["101.0"],
        ):
            with self.subTest(close=closes[-1]):
                with self.assertRaises(ValueError):
                    target(closes)

        with self.assertRaises(ValueError):
            target(None)

    def test_rejects_non_finite_returns(self):
        with self.assertRaises(ValueError):
            target([1e-308] + [1e308] * 63)

    def test_rejects_non_finite_annualized_volatility(self):
        closes = [1.0]
        for index in range(63):
            closes.append(1e308 if index % 2 == 0 else 1.0)
        with self.assertRaises(ValueError):
            target(closes)

    def test_rejects_unrepresentably_large_close(self):
        with self.assertRaises(ValueError):
            target([10**400] + [100.0] * 63)


if __name__ == "__main__":
    unittest.main()
