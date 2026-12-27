import unittest
from decimal import Decimal
from fractions import Fraction

from copilot71 import weights


class Budget71Tests(unittest.TestCase):
    def test_selects_first_maximum_in_alphabetical_order(self):
        self.assertEqual(weights([0.3, 0.8, 0.8, 0.4], [0.3, 0.2, 0.05, 0.1]),
                         (0.0, 0.5, 0.0, 0.0))

    def test_caps_small_volatility_and_supports_numeric_sequences(self):
        self.assertEqual(weights((1, 0, -1, 0), (0.1, 0, 0, 0)),
                         (1.0, 0.0, 0.0, 0.0))
        self.assertEqual(weights([0, 0, Fraction(1, 2), 0],
                                 [0, 0, Decimal("0.05"), 0]),
                         (0.0, 0.0, 1.0, 0.0))
        self.assertEqual(weights([0, 0, 0, 1], [0, 0, 0, 5e-324]),
                         (0.0, 0.0, 0.0, 1.0))
        self.assertEqual(weights([0, 0, 0, 1], [0, 0, 0, 10**400]),
                         (0.0, 0.0, 0.0, 0.0))
        for volatility in (10**309, Decimal("1e309"), Fraction(10**309)):
            with self.subTest(volatility=volatility):
                self.assertEqual(weights([1, 0, 0, 0], [volatility, 0, 0, 0])[0],
                                 1e-310)

    def test_cash_for_nonpositive_efficiency_or_winner_volatility(self):
        self.assertEqual(weights([-1, 0, 0, -0.5], [1, 1, 1, 1]), (0.0,) * 4)
        self.assertEqual(weights([1, 1, 0, 0], [0, 0.2, 0.1, 0.1]), (0.0,) * 4)

    def test_rejects_invalid_inputs_even_for_unselected_markets(self):
        invalid = [
            (None, [1] * 4), ([0] * 3, [1] * 4), ([0] * 4, [1] * 5),
            ([0, 0, 0, 1.01], [1] * 4), ([-1.01, 0, 0, 0], [1] * 4),
            ([1, 0, 0, 0], [1, -0.01, 1, 1]),
            ([1, 0, 0, 0], [1, float("nan"), 1, 1]),
            ([1, 0, 0, 0], [1, float("inf"), 1, 1]),
            ([Decimal("sNaN"), 0, 0, 0], [1] * 4),
            ([True, 0, 0, 0], [1] * 4), (["1", 0, 0, 0], [1] * 4),
            ([1 + 0j, 0, 0, 0], [1] * 4),
        ]
        for eff, vol in invalid:
            with self.subTest(eff=eff, vol=vol), self.assertRaises(ValueError):
                weights(eff, vol)


if __name__ == "__main__":
    unittest.main()
