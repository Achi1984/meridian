import unittest
from math import fsum

from decompose import decompose


def stressed(fills):
    return fsum(net - 2 * cost for _, _, _, _, net, cost in fills)


class DecomposeTest(unittest.TestCase):
    def test_signed_contributions_and_reconciliation(self):
        old = [
            (1, "BTC", 10, 2, 8, 1),
            (1, "ETH", 5, 2, -3, 0.5),
            (3, "BTC", 2, 4, 6, 1),
        ]
        new = [
            (1, "BTC", 5, 2, 4, 0.5),
            (3, "BTC", 2, 4, 8, 1.5),
            (5, "SOL", 3, 6, -2, 0.5),
        ]

        result = decompose(old, new)

        self.assertEqual(result, {"resized": -2, "added": -3, "removed": 4})
        self.assertAlmostEqual(fsum(result.values()), stressed(new) - stressed(old),
                               delta=1e-8)

    def test_start_end_and_coin_are_part_of_the_key(self):
        old = [(1, "BTC", 1, 2, 10, 1)]
        new = [(1, "BTC", 1, 3, 5, 1), (1, "ETH", 1, 2, 2, 0.5),
               (0, "BTC", 1, 2, 4, 1)]
        self.assertEqual(decompose(old, new),
                         {"resized": 0, "added": 6, "removed": -8})

    def test_empty_and_identical_inputs(self):
        fill = (1, "BTC", 1, 2, 10, 1)
        self.assertEqual(decompose([], []), {"resized": 0, "added": 0, "removed": 0})
        self.assertEqual(decompose([fill], [fill]),
                         {"resized": 0, "added": 0, "removed": 0})

    def test_duplicate_keys_are_rejected_on_either_side(self):
        fill = (1, "BTC", 1, 2, 10, 1)
        duplicate = (1, "BTC", 2, 2, 20, 2)
        for old, new in (([fill, duplicate], []), ([], [fill, duplicate])):
            with self.subTest(old=old, new=new):
                with self.assertRaisesRegex(ValueError, "duplicate fill key"):
                    decompose(old, new)


if __name__ == "__main__":
    unittest.main()
