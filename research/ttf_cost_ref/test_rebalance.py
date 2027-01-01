import math
import unittest

from rebalance import calculate_rebalance


class RebalanceTests(unittest.TestCase):
    def test_full_switch_charges_both_sides(self):
        result = calculate_rebalance(
            {"AAA": 100.0}, 0.0, {"BBB": 1.0}, 7
        )
        fee_rate = 7 / 10_000
        expected_wealth = 100 * (1 - fee_rate) / (1 + fee_rate)

        self.assertAlmostEqual(result["net_wealth"], expected_wealth)
        self.assertAlmostEqual(result["sells"]["AAA"], 100.0)
        self.assertAlmostEqual(result["buys"]["BBB"], expected_wealth)
        self.assertAlmostEqual(result["total_fees"], fee_rate * (100 + expected_wealth))
        self.assertAlmostEqual(result["cash"], 0.0)

    def test_half_weight_keeps_remainder_as_cash(self):
        result = calculate_rebalance(
            {"AAA": 100.0}, 0.0, {"AAA": 0.5}, 7
        )

        self.assertAlmostEqual(result["positions"]["AAA"] / result["net_wealth"], 0.5)
        self.assertAlmostEqual(result["cash"] / result["net_wealth"], 0.5)
        self.assertAlmostEqual(result["net_wealth"], 100.0 - result["total_fees"])

    def test_seven_and_fourteen_basis_point_rates(self):
        results = [
            calculate_rebalance({"AAA": 100.0}, 0.0, {"BBB": 1.0}, fee_bps)
            for fee_bps in (7, 14)
        ]

        self.assertGreater(results[0]["net_wealth"], results[1]["net_wealth"])
        for fee_bps, result in zip((7, 14), results):
            fee_rate = fee_bps / 10_000
            self.assertAlmostEqual(
                result["net_wealth"], result["initial_wealth"] - result["total_fees"]
            )
            self.assertAlmostEqual(
                result["net_wealth"], 100 * (1 - fee_rate) / (1 + fee_rate)
            )
            self.assertGreater(result["total_fees"], 0.0)
            self.assertAlmostEqual(result["cash"], 0.0)

    def test_cash_never_goes_negative(self):
        cases = (
            ({"AAA": 100.0}, 0.0, {"BBB": 1.0}),
            ({}, 100.0, {"AAA": 1.0}),
            ({"AAA": 25.0}, 75.0, {"AAA": 0.1, "BBB": 0.2, "CCC": 0.7}),
        )
        for case in cases:
            result = calculate_rebalance(*case, 14)
            self.assertGreaterEqual(result["cash_after_sales"], 0.0)
            self.assertGreaterEqual(result["cash"], 0.0)
            self.assertAlmostEqual(
                result["cash"],
                result["net_wealth"] * (1 - math.fsum(case[2].values())),
            )
            self.assertAlmostEqual(
                math.fsum(result["positions"].values()) + result["cash"],
                result["net_wealth"],
            )
            self.assertAlmostEqual(
                result["net_wealth"],
                result["initial_wealth"] - result["total_fees"],
            )

    def test_high_valid_fee_and_zero_wealth(self):
        high_fee = calculate_rebalance(
            {"OLD": 100.0}, 0.0, {"NEW": 1.0}, 9_999
        )
        self.assertAlmostEqual(high_fee["net_wealth"], 100 * 0.0001 / 1.9999)
        self.assertAlmostEqual(high_fee["cash"], 0.0)

        zero_wealth = calculate_rebalance({}, 0.0, {"NEW": 1.0}, 7)
        self.assertEqual(zero_wealth["net_wealth"], 0.0)
        self.assertEqual(zero_wealth["total_fees"], 0.0)

    def test_invalid_inputs(self):
        invalid_cases = (
            ({"AAA": -1.0}, 0.0, {"AAA": 1.0}, 7),
            ({"AAA": 1.0}, float("nan"), {"AAA": 1.0}, 7),
            ({}, 1.0, {"AAA": 1.01}, 7),
            ({}, 1.0, {"AAA": 0.5, "BBB": 0.5001}, 7),
            ({}, 1.0, {"AAA": 1.0}, -1),
            ({}, 1.0, {"AAA": 1.0}, float("inf")),
            ({}, 1.0, {"AAA": 1.0}, 10_000),
        )
        for args in invalid_cases:
            with self.subTest(args=args), self.assertRaises(ValueError):
                calculate_rebalance(*args)


if __name__ == "__main__":
    unittest.main()
