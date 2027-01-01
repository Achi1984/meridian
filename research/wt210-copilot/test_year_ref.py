import unittest

from year_ref import exclude


class ExcludeTests(unittest.TestCase):
    def test_excludes_every_trade_in_each_year_and_compounds(self):
        rows = [
            (2022, 0.1, 0.05),
            (2023, -0.2, -0.25),
            (2023, 0.5, 0.4),
            (2024, -0.1, -0.15),
        ]
        result = exclude(rows)
        self.assertEqual(set(result), {2022, 2023, 2024})
        for year, expected in {
            2022: (162.0, 133.875, 0.2),
            2023: (148.5, 133.875, 0.1),
            2024: (198.0, 165.375, 0.2),
        }.items():
            for actual, value in zip(result[year], expected):
                self.assertAlmostEqual(actual, value)
        self.assertEqual(rows[1], (2023, -0.2, -0.25))

    def test_single_year_leaves_starting_capital_and_no_drawdown(self):
        self.assertEqual(exclude([(2025, -0.5, -0.6)]), {2025: (150.0, 150.0, 0.0)})

    def test_drawdown_uses_running_peak_and_normal_returns(self):
        result = exclude([
            (2020, 0.0, 0.0),
            (2021, 1.0, 0.0),
            (2021, -0.1, -0.5),
            (2021, -0.2, -0.5),
            (2021, 0.5, 0.0),
        ])
        capital, double_capital, drawdown = result[2020]
        self.assertAlmostEqual(capital, 324.0)
        self.assertAlmostEqual(double_capital, 37.5)
        self.assertAlmostEqual(drawdown, 0.28)

    def test_total_loss_has_full_drawdown(self):
        self.assertEqual(
            exclude([(2020, 0.0, 0.0), (2021, -1.0, -1.0)])[2020],
            (0.0, 0.0, 1.0),
        )


if __name__ == "__main__":
    unittest.main()
