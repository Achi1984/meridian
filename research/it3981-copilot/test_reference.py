import unittest
from datetime import datetime, timezone

from reference import DAY, DAYS, valid


def rows_for(cutoff):
    first = (cutoff // DAY - DAYS) * DAY
    return [(first + i * DAY, i + 1, 1440) for i in range(DAYS)]


class IntSubclass(int):
    pass


class ListSubclass(list):
    pass


class TupleSubclass(tuple):
    pass


class ReferenceTests(unittest.TestCase):
    def setUp(self):
        self.cutoff = int(datetime(2024, 3, 1, tzinfo=timezone.utc).timestamp())
        self.rows = rows_for(self.cutoff)

    def test_valid_cutoffs_and_leap_day(self):
        for cutoff in (self.cutoff, self.cutoff + 1, self.cutoff + DAY - 1,
                       DAYS * DAY + 1, DAYS * DAY + DAY):
            with self.subTest(cutoff=cutoff):
                self.assertTrue(valid(rows_for(cutoff), cutoff))
        self.assertEqual(self.rows[-1][0], int(
            datetime(2024, 2, 29, tzinfo=timezone.utc).timestamp()))

    def test_cutoff_types_and_lower_bound(self):
        for cutoff in (None, True, False, 1.0, "1", -1, 0,
                       DAYS * DAY - 1, DAYS * DAY, IntSubclass(self.cutoff)):
            with self.subTest(cutoff=cutoff):
                self.assertFalse(valid(self.rows, cutoff))

    def test_collection_and_row_shapes(self):
        for rows in (None, tuple(self.rows), ListSubclass(self.rows), iter(self.rows),
                     [], self.rows[:-1], self.rows + [self.rows[-1]]):
            with self.subTest(rows=type(rows).__name__):
                self.assertFalse(valid(rows, self.cutoff))
        for row in (None, list(self.rows[0]), TupleSubclass(self.rows[0]),
                    (), (1, 2), (1, 2, 3, 4)):
            with self.subTest(row=row):
                rows = self.rows.copy()
                rows[0] = row
                self.assertFalse(valid(rows, self.cutoff))

    def test_invalid_field_types(self):
        for index in range(3):
            for value in (True, False, 1.0, "1", None, IntSubclass(1)):
                with self.subTest(index=index, value=value):
                    rows = self.rows.copy()
                    row = list(rows[0])
                    row[index] = value
                    rows[0] = tuple(row)
                    self.assertFalse(valid(rows, self.cutoff))

    def test_invalid_close_and_minutes(self):
        for index, value in ((1, 0), (1, -1), (2, 0), (2, 1439), (2, 1441)):
            with self.subTest(index=index, value=value):
                rows = self.rows.copy()
                row = list(rows[100])
                row[index] = value
                rows[100] = tuple(row)
                self.assertFalse(valid(rows, self.cutoff))

    def test_gap_duplicate_order_and_shift(self):
        for label, change in (
            ("gap", lambda rows: rows.__setitem__(100, (rows[100][0] + DAY, 1, 1440))),
            ("duplicate", lambda rows: rows.__setitem__(100, rows[99])),
            ("reversed", lambda rows: rows.reverse()),
            ("swap", lambda rows: rows.__setitem__(slice(99, 101), rows[99:101][::-1])),
            ("shifted", lambda rows: rows.__setitem__(100, (rows[100][0] + 1, 1, 1440))),
        ):
            with self.subTest(label=label):
                rows = self.rows.copy()
                change(rows)
                self.assertFalse(valid(rows, self.cutoff))

    def test_stale_future_and_milliseconds(self):
        for shift in (-DAY, DAY):
            rows = [(start + shift, close, minutes) for start, close, minutes in self.rows]
            with self.subTest(shift=shift):
                self.assertFalse(valid(rows, self.cutoff))
        millis = [(start * 1000, close, minutes) for start, close, minutes in self.rows]
        self.assertFalse(valid(millis, self.cutoff))
        self.assertFalse(valid(self.rows, self.cutoff * 1000))
        self.assertFalse(valid(millis, self.cutoff * 1000))
        self.assertFalse(valid(self.rows, self.cutoff + DAY))

    def test_midnight_rollover(self):
        rows = rows_for(self.cutoff - 1)
        self.assertTrue(valid(rows, self.cutoff - 1))
        self.assertFalse(valid(rows, self.cutoff))
        self.assertTrue(valid(self.rows, self.cutoff))


if __name__ == "__main__":
    unittest.main()
