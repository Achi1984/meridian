import unittest

from month_ref import omit


class OmitTests(unittest.TestCase):
    def test_empty_rows(self):
        self.assertEqual(omit([]), dict.fromkeys(range(1, 12), 0.0))

    def test_multiple_rows_and_missing_months(self):
        rows = [(1, 3.5), (11, -2.0), (1, -1.0), (5, 4.0)]
        expected = dict.fromkeys(range(1, 12), 4.5)
        expected.update({1: 2.0, 5: 0.5, 11: 6.5})
        self.assertEqual(omit(rows), expected)
        self.assertEqual(rows, [(1, 3.5), (11, -2.0), (1, -1.0), (5, 4.0)])

    def test_each_month_is_omitted(self):
        rows = [(month, float(month)) for month in range(1, 12)]
        self.assertEqual(omit(rows), {month: 66.0 - month for month in range(1, 12)})

    def test_omitted_large_value_does_not_hide_small_values(self):
        self.assertEqual(omit([(1, 1e16), (2, 1.0)])[1], 1.0)

    def test_retained_values_are_summed_accurately(self):
        rows = [(2, 1e16), (2, 1.0), (2, -1e16)]
        self.assertEqual(omit(rows)[1], 1.0)


if __name__ == "__main__":
    unittest.main()
