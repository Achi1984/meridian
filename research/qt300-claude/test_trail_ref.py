import unittest

from trail_ref import exit_index


class ExitIndexTest(unittest.TestCase):
    def test_no_trigger_returns_last(self):
        self.assertEqual(exit_index([0, 1, 2, 3]), 3)

    def test_trigger_exits_one_later(self):
        self.assertEqual(exit_index([0, 4, 3, 2, 5, 6]), 4)

    def test_exactly_half_triggers(self):
        self.assertEqual(exit_index([0, 2, 1, 9]), 3)

    def test_trigger_at_last_index_capped(self):
        self.assertEqual(exit_index([0, 4, 3, 2]), 3)

    def test_nonpositive_max_never_triggers(self):
        self.assertEqual(exit_index([0, -1, -3, -2]), 3)
        self.assertEqual(exit_index([0, 0, -1, 0]), 3)

    def test_index_zero_ignored(self):
        self.assertEqual(exit_index([10, 1, 2, 3]), 3)

    def test_first_step_can_trigger_only_with_positive_max(self):
        self.assertEqual(exit_index([0, 5, 2, 1, 1]), 3)

    def test_short_lists(self):
        self.assertEqual(exit_index([1.0]), 0)
        self.assertEqual(exit_index([0, 1]), 1)

    def test_invalid(self):
        for bad in ([], [0, float("nan")], [0, float("inf")], [0, "1"], [0, True]):
            with self.assertRaises(ValueError):
                exit_index(bad)


if __name__ == "__main__":
    unittest.main()
