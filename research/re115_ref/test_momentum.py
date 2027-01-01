import unittest

from momentum import top


def prices(first, last, middle=1):
    return [first] + [middle] * 251 + [last]


class MomentumTests(unittest.TestCase):
    def test_orders_by_return_not_price_or_absolute_gain(self):
        data = {
            "ACWI": prices(100, 110),
            "GLD": prices(10, 12),
            "DBC": prices(1000, 1150),
            "SHY": prices(100, 90),
        }
        self.assertEqual(top(data), ["GLD", "DBC"])

    def test_ties_at_cutoff_are_alphabetical(self):
        data = {
            "SHY": prices(100, 110),
            "GLD": prices(50, 55),
            "DBC": prices(10, 11),
            "ACWI": prices(100, 120),
        }
        self.assertEqual(top(data), ["ACWI", "DBC"])

    def test_all_equal_returns_are_alphabetical(self):
        data = {
            "SHY": prices(10, 10),
            "GLD": prices(20, 20),
            "DBC": prices(30, 30),
            "ACWI": prices(40, 40),
        }
        self.assertEqual(top(data), ["ACWI", "DBC"])

    def test_uses_endpoints_and_handles_losses_without_mutation(self):
        data = {
            "SHY": prices(100, 80, 999),
            "GLD": prices(100, 70, 999),
            "DBC": prices(100, 90, 1),
            "ACWI": prices(100, 95, 1),
        }
        original = {symbol: values[:] for symbol, values in data.items()}
        self.assertEqual(top(data), ["ACWI", "DBC"])
        self.assertEqual(data, original)


if __name__ == "__main__":
    unittest.main()
