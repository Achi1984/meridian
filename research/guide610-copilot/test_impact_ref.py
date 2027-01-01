import unittest

from impact_ref import impact


class ImpactTests(unittest.TestCase):
    def test_signed_net_r_components(self):
        cases = [
            ([], [], (0, 0, 0, 0)),
            ([-2, -3], [], (5, 0, 0, 5)),
            ([2, 3], [], (0, 5, 0, -5)),
            ([], [2, -3], (0, 0, -1, -1)),
            ([-2, 3, 0, -1, 4], [2, -0.5, 0], (3, 7, 1.5, -2.5)),
            ([-0.1, 0.2, -0.3], [0.4, -0.05], (0.4, 0.2, 0.35, 0.55)),
            ([0, 0], [0], (0, 0, 0, 0)),
        ]
        for removed, added, expected in cases:
            with self.subTest(removed=removed, added=added):
                result = impact(removed, added)
                self.assertIsInstance(result, tuple)
                self.assertEqual(len(result), 4)
                for actual, target in zip(result, expected):
                    self.assertAlmostEqual(actual, target)
                self.assertAlmostEqual(result[3], sum(added) - sum(removed))

    def test_inputs_are_not_modified(self):
        removed = [-2, 3, 0]
        added = [1, -0.5]
        impact(removed, added)
        self.assertEqual(removed, [-2, 3, 0])
        self.assertEqual(added, [1, -0.5])


if __name__ == "__main__":
    unittest.main()
