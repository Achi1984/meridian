import unittest

from oi_ref import rising


DAY = "2026-01-02"


def row(time, value="100", symbol="BTCUSDT", day=DAY):
    return {
        "create_time": f"{day} {time}",
        "symbol": symbol,
        "sum_open_interest": value,
    }


class TestRising(unittest.TestCase):
    def test_strict_comparison_in_any_order(self):
        for later, expected in (("100.01", True), ("100", False), ("99.99", False)):
            with self.subTest(later=later):
                self.assertIs(rising([row("00:15:00", later), row("00:05:00")], DAY), expected)

    def test_decimal_precision(self):
        rows = [row("00:05:00", "10000000000000000"),
                row("00:15:00", "10000000000000001")]
        self.assertIs(rising(rows, DAY), True)

    def test_only_exact_target_rows_count(self):
        rows = [
            row("00:05:00", "1", symbol="ETHUSDT"),
            row("00:15:00", "1", day="2026-01-03"),
            row("00:05:01", "1"),
            row("00:15:00.000", "1"),
            row("00:05:00", "100"),
            row("00:15:00", "101"),
        ]
        self.assertIs(rising(rows, DAY), True)
        self.assertIsNone(rising(rows[:4], DAY))

    def test_missing_and_duplicate_measurements(self):
        first = row("00:05:00")
        last = row("00:15:00", "101")
        for rows in ([], [first], [last], [first, first, last], [first, last, last]):
            with self.subTest(rows=rows):
                self.assertIsNone(rising(rows, DAY))

    def test_invalid_or_nonpositive_measurements(self):
        for value in (None, "", "bad", "NaN", "sNaN", "Infinity", "-Infinity",
                      "0", "-1", True, False):
            for time in ("00:05:00", "00:15:00"):
                with self.subTest(value=value, time=time):
                    rows = [row("00:05:00"), row("00:15:00")]
                    rows[0 if time == "00:05:00" else 1]["sum_open_interest"] = value
                    self.assertIsNone(rising(rows, DAY))
        missing = row("00:05:00")
        del missing["sum_open_interest"]
        self.assertIsNone(rising([missing, row("00:15:00")], DAY))

    def test_invalid_day(self):
        for day in ("2026-02-30", "20260102", "", None):
            with self.subTest(day=day):
                self.assertIsNone(rising([], day))


if __name__ == "__main__":
    unittest.main()
