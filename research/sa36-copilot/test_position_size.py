import unittest
from decimal import Decimal

from position_size import long_position_size


class LongPositionSizeTests(unittest.TestCase):
    def test_sizes_by_stop_risk(self):
        self.assertEqual(
            long_position_size(10_000, 100, 90, 1, 0, 0),
            4,
        )

    def test_sizes_by_nominal_limit(self):
        self.assertEqual(
            long_position_size(10_000, 100, 99, 0.1, 0, 0),
            30,
        )

    def test_exact_whole_unit_boundary(self):
        self.assertEqual(
            long_position_size(10_000, 100, 90, 0, 0, 0),
            5,
        )

    def test_exact_risk_boundary_with_nonzero_cost(self):
        self.assertEqual(
            long_position_size(10_000, 100, 91, 1, 0, 0),
            5,
        )

    def test_exact_non_binary_nominal_boundary(self):
        self.assertEqual(
            long_position_size(100, 0.1, 0.0999, 0, 0, 0),
            300,
        )

    def test_near_integer_risk_ratio_rounds_down_exactly(self):
        self.assertEqual(
            long_position_size(
                Decimal("1"),
                Decimal("0.0011"),
                Decimal("0.0001"),
                Decimal("1e-30"),
                0,
                0,
            ),
            4,
        )

    def test_accepts_supported_extreme_decimal_values(self):
        self.assertEqual(
            long_position_size(
                10_000,
                100,
                90,
                Decimal("1.5e-300"),
                0,
                0,
            ),
            4,
        )
        self.assertEqual(
            long_position_size(Decimal("1e300"), 100, 99, 0, 0, 0),
            3 * 10**297,
        )

    def test_returns_zero_when_less_than_one_unit_fits(self):
        self.assertEqual(
            long_position_size(100, 100, 99, 1, 0, 0),
            0,
        )

    def test_values_below_entry_gates_are_allowed(self):
        self.assertGreater(
            long_position_size(10_000, 100, 90, 0, 0.009999, 0.099999),
            0,
        )

    def test_entry_gates_are_inclusive(self):
        blocked_inputs = (
            {"daily_loss_fraction": 0.01},
            {"drawdown_fraction": 0.10},
            {"has_open_position": True},
        )
        for overrides in blocked_inputs:
            with self.subTest(overrides=overrides):
                inputs = {
                    "equity": 10_000,
                    "entry_price": 100,
                    "stop_price": 90,
                    "cost_per_unit": 0,
                    "daily_loss_fraction": 0,
                    "drawdown_fraction": 0,
                    "has_open_position": False,
                }
                inputs.update(overrides)
                self.assertEqual(long_position_size(**inputs), 0)

    def test_rejects_invalid_numeric_inputs(self):
        valid = {
            "equity": 10_000,
            "entry_price": 100,
            "stop_price": 90,
            "cost_per_unit": 0,
            "daily_loss_fraction": 0,
            "drawdown_fraction": 0,
        }
        invalid_cases = (
            {"equity": 0},
            {"equity": -1},
            {"equity": float("inf")},
            {"equity": Decimal("NaN")},
            {"equity": Decimal("1e100000000")},
            {"entry_price": 0},
            {"entry_price": float("inf")},
            {"stop_price": 100},
            {"stop_price": -1},
            {"stop_price": None},
            {"cost_per_unit": -1},
            {"cost_per_unit": Decimal("Infinity")},
            {"cost_per_unit": Decimal("1e-100000000")},
            {"daily_loss_fraction": -0.01},
            {"daily_loss_fraction": float("nan")},
            {"daily_loss_fraction": 1.01},
            {"drawdown_fraction": -0.01},
            {"drawdown_fraction": Decimal("sNaN")},
            {"drawdown_fraction": 1.01},
            {"entry_price": True},
            {"equity": True},
            {"cost_per_unit": "1"},
        )
        for override in invalid_cases:
            with self.subTest(override=override):
                inputs = valid.copy()
                inputs.update(override)
                with self.assertRaises(ValueError):
                    long_position_size(**inputs)

    def test_rejects_non_boolean_position_state(self):
        with self.assertRaises(ValueError):
            long_position_size(10_000, 100, 90, 0, 0, 0, has_open_position=1)


if __name__ == "__main__":
    unittest.main()
