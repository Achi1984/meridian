import unittest

from bread import adjust


class AdjustTests(unittest.TestCase):
    def test_breadth_threshold_floor_and_missing(self):
        for raw, reduced in [(0.25, 0.25), (0.5, 0.25), (0.75, 0.5), (1, 0.75)]:
            for breadth in (0, 0.499):
                with self.subTest(raw=raw, breadth=breadth):
                    self.assertEqual(adjust([raw], [breadth]), [reduced])
            for breadth in (0.5, 1, None):
                with self.subTest(raw=raw, breadth=breadth):
                    self.assertEqual(adjust([raw], [breadth]), [raw])

    def test_monthly_increase_limit_and_immediate_decrease(self):
        self.assertEqual(
            adjust([1, 1, 1, 1, 0.25, 1, 1, 1], [0, None, None, None, 1, 1, 1, 1]),
            [0.75, 1, 1, 1, 0.25, 0.5, 0.75, 1],
        )

    def test_reduction_precedes_increase_limit(self):
        self.assertEqual(adjust([0.25, 1, 1], [1, 0.4, None]), [0.25, 0.5, 0.75])

    def test_empty_and_mismatched_lists(self):
        self.assertEqual(adjust([], []), [])
        with self.assertRaises(ValueError):
            adjust([1], [])
        with self.assertRaises(ValueError):
            adjust([], [None])


if __name__ == "__main__":
    unittest.main()
