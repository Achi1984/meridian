import unittest

from research.re114_ref.reserve import weights


class ReserveWeightsTest(unittest.TestCase):
    def test_allowed_quotas(self):
        cases = (
            (0.25, [1 / 12, 1 / 12, 1 / 12, 0.75]),
            (0.5, [1 / 6, 1 / 6, 1 / 6, 0.5]),
            (0.75, [0.25, 0.25, 0.25, 0.25]),
            (1, [1 / 3, 1 / 3, 1 / 3, 0]),
        )
        for q, expected in cases:
            with self.subTest(q=q):
                result = weights(q)
                self.assertEqual(result, expected)
                self.assertAlmostEqual(sum(result), 1)

    def test_rejects_other_quotas(self):
        for q in (-0.25, 0, 0.3, 1.25, True, False, None, "0.5"):
            with self.subTest(q=q):
                with self.assertRaises(ValueError):
                    weights(q)


if __name__ == "__main__":
    unittest.main()
