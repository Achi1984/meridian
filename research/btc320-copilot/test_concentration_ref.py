import unittest

from concentration_ref import concentration


class ConcentrationTest(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(concentration([]), (0, 0, 0))

    def test_single_date_and_repetitions(self):
        self.assertEqual(concentration(["2027-01-01"] * 4), (1, 1, 1))

    def test_all_dates_distinct(self):
        self.assertEqual(
            concentration(["2027-01-01", "2027-01-02", "2027-01-03"]),
            (3, 1 / 3, 3),
        )

    def test_uneven_counts_and_order(self):
        dates = ["2027-01-01", "2027-01-02", "2027-01-01", "2027-01-03"]
        original = dates.copy()
        distinct, largest, effective = concentration(dates)
        self.assertEqual(distinct, 3)
        self.assertEqual(largest, 0.5)
        self.assertAlmostEqual(effective, 8 / 3)
        self.assertEqual(concentration(list(reversed(dates))), (distinct, largest, effective))
        self.assertEqual(dates, original)


if __name__ == "__main__":
    unittest.main()
