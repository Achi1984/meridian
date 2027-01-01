import unittest

from reference import MINUTE_MS, coverage


class CoverageTests(unittest.TestCase):
    def test_half_open_interval_and_duplicate_valid_rows(self):
        begin = 10 * MINUTE_MS
        end = begin + 4 * MINUTE_MS
        rows = [
            {"ms": begin - MINUTE_MS, "valid": False},
            {"ms": begin, "valid": True},
            {"ms": begin, "valid": True},
            {"ms": begin + 2 * MINUTE_MS, "valid": True},
            {"ms": end, "valid": False},
        ]

        result = coverage(rows, begin, end)

        self.assertEqual(result["expected"], 4)
        self.assertEqual(result["valid_minutes"], [begin, begin + 2 * MINUTE_MS])
        self.assertEqual(result["missing_minutes"], [begin + MINUTE_MS, begin + 3 * MINUTE_MS])
        self.assertEqual(result["explicit_gap_minutes"], [])
        self.assertEqual(result["gaps"], [
            {"start": begin + MINUTE_MS, "end": begin + 2 * MINUTE_MS, "minutes": 1},
            {"start": begin + 3 * MINUTE_MS, "end": end, "minutes": 1},
        ])

    def test_explicit_and_missing_minutes_merge_into_edge_gaps(self):
        begin = 20 * MINUTE_MS
        end = begin + 6 * MINUTE_MS
        rows = [
            {"ms": begin + MINUTE_MS, "valid": False},
            {"ms": begin + 2 * MINUTE_MS, "valid": True},
            {"ms": begin + 3 * MINUTE_MS, "valid": True},
            {"ms": begin + 4 * MINUTE_MS, "valid": False},
        ]

        result = coverage(rows, begin, end)

        self.assertEqual(result["missing_minutes"], [begin, begin + 5 * MINUTE_MS])
        self.assertEqual(result["explicit_gap_minutes"], [begin + MINUTE_MS, begin + 4 * MINUTE_MS])
        self.assertEqual(result["gaps"], [
            {"start": begin, "end": begin + 2 * MINUTE_MS, "minutes": 2},
            {"start": begin + 4 * MINUTE_MS, "end": end, "minutes": 2},
        ])
        self.assertEqual(result["longest_gap"], result["gaps"][0])

    def test_conflicting_duplicate_status_is_a_gap(self):
        begin = 30 * MINUTE_MS
        rows = [
            {"ms": begin, "valid": True},
            {"ms": begin, "valid": False},
        ]

        result = coverage(rows, begin, begin + MINUTE_MS)

        self.assertEqual(result["valid_minutes"], [])
        self.assertEqual(result["missing_minutes"], [])
        self.assertEqual(result["explicit_gap_minutes"], [])
        self.assertEqual(result["conflicting_minutes"], [begin])
        self.assertEqual(result["longest_gap"], {
            "start": begin,
            "end": begin + MINUTE_MS,
            "minutes": 1,
        })

    def test_same_status_explicit_duplicates_remain_one_gap(self):
        begin = 40 * MINUTE_MS
        rows = [
            {"ms": begin, "valid": False},
            {"ms": begin, "valid": False},
        ]

        result = coverage(rows, begin, begin + MINUTE_MS)

        self.assertEqual(result["explicit_gap_minutes"], [begin])
        self.assertEqual(result["conflicting_minutes"], [])

    def test_rejects_non_minute_windows_and_bad_rows(self):
        begin = 50 * MINUTE_MS
        with self.assertRaises(ValueError):
            coverage([], begin + 1, begin + 2 * MINUTE_MS)
        with self.assertRaises(ValueError):
            coverage([], begin, begin)
        with self.assertRaises(ValueError):
            coverage([{"ms": begin, "valid": 1}], begin, begin + MINUTE_MS)
        with self.assertRaises(ValueError):
            coverage([{"ms": begin + 1, "valid": True}], begin, begin + MINUTE_MS)


if __name__ == "__main__":
    unittest.main()
