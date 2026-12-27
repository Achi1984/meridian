import unittest

from research.re112_ref.weights import targets


class TargetWeightsTests(unittest.TestCase):
    def test_supported_symbols(self):
        for symbol in ("ACWI", "USMV", "QUAL"):
            with self.subTest(symbol=symbol):
                weights = targets(symbol)
                self.assertEqual(weights, {symbol: 2 / 3, "GLD": 1 / 3})
                self.assertAlmostEqual(sum(weights.values()), 1)

    def test_unsupported_symbols_are_rejected(self):
        for symbol in ("GLD", "SPY", "acwi", ""):
            with self.subTest(symbol=symbol):
                with self.assertRaises(ValueError):
                    targets(symbol)

    def test_non_strings_are_rejected(self):
        for symbol in (None, 1, ["ACWI"]):
            with self.subTest(symbol=symbol):
                with self.assertRaises(TypeError):
                    targets(symbol)

    def test_results_are_independent(self):
        weights = targets("ACWI")
        weights["GLD"] = 0
        self.assertEqual(targets("ACWI")["GLD"], 1 / 3)


if __name__ == "__main__":
    unittest.main()
