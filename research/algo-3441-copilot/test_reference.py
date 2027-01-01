import unittest

from reference import leave_best_three_after_cost_stress


def synthetic_trades():
    return [
        {
            "trade_id": "A",
            "gross_pnl": 16.0,
            "fees": 2.0,
            "slippage": 2.0,
            "funding_pnl": 0.0,
        },
        {
            "trade_id": "B",
            "gross_pnl": 14.0,
            "fees": 0.1,
            "slippage": 0.1,
            "funding_pnl": 0.0,
        },
        {
            "trade_id": "C",
            "gross_pnl": 11.7,
            "fees": 0.1,
            "slippage": 0.1,
            "funding_pnl": 0.3,
        },
        {
            "trade_id": "D",
            "gross_pnl": 11.0,
            "fees": 0.1,
            "slippage": 0.1,
            "funding_pnl": -0.2,
        },
        {
            "trade_id": "E",
            "gross_pnl": 10.0,
            "fees": 0.1,
            "slippage": 0.1,
            "funding_pnl": 0.0,
        },
    ]


class TestConcentrationReference(unittest.TestCase):
    def test_omits_three_best_stressed_closures_and_retains_the_others(self):
        result = leave_best_three_after_cost_stress(synthetic_trades())

        self.assertEqual(result["excluded_ids"], ("B", "C", "D"))
        self.assertEqual(result["retained_ids"], ("E", "A"))
        self.assertEqual(
            tuple(row["trade_id"] for row in result["ranked"]),
            ("B", "C", "D", "E", "A"),
        )
        self.assertEqual(
            tuple(row["omitted"] for row in result["ranked"]),
            (True, True, True, False, False),
        )

    def test_doubled_fees_and_slippage_change_ranking_and_exclusion(self):
        result = leave_best_three_after_cost_stress(synthetic_trades())
        ranked_by_original_net = sorted(
            result["ranked"], key=lambda row: (-row["net_pnl"], row["trade_id"])
        )

        self.assertEqual(
            tuple(row["trade_id"] for row in ranked_by_original_net[:3]),
            ("B", "A", "C"),
        )
        self.assertEqual(result["excluded_ids"], ("B", "C", "D"))
        self.assertNotIn("A", result["excluded_ids"])
        self.assertIn("D", result["excluded_ids"])

    def test_funding_is_unchanged_in_stressed_net(self):
        source = next(trade for trade in synthetic_trades() if trade["trade_id"] == "C")
        result = leave_best_three_after_cost_stress([source])
        row = result["ranked"][0]

        self.assertEqual(row["funding_pnl"], source["funding_pnl"])
        self.assertAlmostEqual(
            row["stressed_net_pnl"],
            source["gross_pnl"] - 2 * source["fees"] - 2 * source["slippage"]
            + source["funding_pnl"],
        )

    def test_duplicate_trade_ids_are_rejected(self):
        trades = synthetic_trades()
        trades.append(dict(trades[0]))

        with self.assertRaisesRegex(ValueError, "duplicate trade_id: A"):
            leave_best_three_after_cost_stress(trades)


if __name__ == "__main__":
    unittest.main()
