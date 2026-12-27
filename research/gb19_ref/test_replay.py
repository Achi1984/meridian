import unittest

from replay import path


class PathTests(unittest.TestCase):
    def test_empty_rows(self):
        self.assertEqual(path([]), [])

    def test_accepts_first_row(self):
        rows = [(1, 4, "BTC")]
        self.assertEqual(path(rows), rows)

    def test_scans_all_rows_and_requires_entry_after_last_exit(self):
        rows = [
            (1, 5, "BTC"),
            (2, 3, "ETH"),
            (5, 8, "SOL"),
            (6, 9, "ADA"),
            (9, 10, "XRP"),
            (10, 12, "DOGE"),
        ]
        self.assertEqual(path(rows), [rows[0], rows[3], rows[5]])


if __name__ == "__main__":
    unittest.main()
