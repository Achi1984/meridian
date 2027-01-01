import unittest

from weights import weights


class WeightsTests(unittest.TestCase):
    def test_re142_allocates_remaining_weight_to_shy(self):
        for q in (0.25, 0.5, 0.75):
            with self.subTest(q=q):
                result = weights(q, "RE142")
                base_weight = q / 3

                self.assertEqual(len(result), 5)
                self.assertEqual(result, (base_weight, base_weight, base_weight, 1 - q, 0.0))
                self.assertAlmostEqual(sum(result), 1.0)

    def test_re143_splits_remaining_weight_between_gold_and_cash(self):
        for q in (0.25, 0.5, 0.75):
            with self.subTest(q=q):
                result = weights(q, "RE143")
                base_weight = q / 3
                reserve_half = (1 - q) / 2

                self.assertEqual(len(result), 5)
                self.assertEqual(
                    result,
                    (base_weight, base_weight, base_weight + reserve_half, 0.0, reserve_half),
                )
                self.assertAlmostEqual(sum(result), 1.0)

    def test_invalid_quota_is_rejected(self):
        for q in (0, 0.3, "0.5", None):
            with self.subTest(q=q):
                with self.assertRaises(ValueError):
                    weights(q, "RE142")

    def test_invalid_model_is_rejected(self):
        with self.assertRaises(ValueError):
            weights(0.5, "RE144")


if __name__ == "__main__":
    unittest.main()
