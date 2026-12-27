import unittest

from filter125 import exposure


class ExposureTests(unittest.TestCase):
    def test_targets_follow_quotes_when_trend_is_one(self):
        self.assertEqual(
            exposure([0.25, 0.5, 0.75, 1], [1, 0, 1, 1]),
            [12.5, 0, 37.5, 50],
        )

    def test_empty_inputs_return_empty_targets(self):
        self.assertEqual(exposure([], []), [])

    def test_requires_lists_of_equal_length(self):
        with self.assertRaises(ValueError):
            exposure((0.5,), [1])
        with self.assertRaises(ValueError):
            exposure([0.5], [])

    def test_rejects_unsupported_quote_or_trend(self):
        with self.assertRaises(ValueError):
            exposure([0.4], [1])
        with self.assertRaises(ValueError):
            exposure([0.5], [2])


if __name__ == "__main__":
    unittest.main()
