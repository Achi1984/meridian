import unittest
from datetime import datetime, timedelta, timezone

from coverage import MINUTE, STREAMS, Observation, coverage


START = datetime(2027, 1, 4, tzinfo=timezone.utc)


class CoverageTests(unittest.TestCase):
    def row(self, stream, seconds=0, run="first", valid=True):
        return Observation(stream, START + timedelta(seconds=seconds), run, valid)

    def test_overlapping_runs_select_earliest_even_if_input_is_out_of_order(self):
        rows = [self.row(stream, 10) for stream in STREAMS]
        rows += [self.row(STREAMS[0], 45, "later"), self.row(STREAMS[1], 5, "earlier")]
        result = coverage(rows, START, START + 2 * MINUTE)
        self.assertEqual((result["expected"], result["paired"]), (2, 1))
        first = result["slots"][0]["streams"]
        self.assertEqual(first[STREAMS[0]]["run"], "first")
        self.assertEqual(first[STREAMS[1]]["run"], "earlier")
        self.assertEqual(result["streams"][STREAMS[0]]["duplicates"], 1)
        self.assertEqual(result["streams"][STREAMS[1]]["duplicates"], 1)
        self.assertTrue(all(result["slots"][1]["streams"][s]["state"] == "missing" for s in STREAMS))

    def test_invalid_first_is_not_replaced_and_streams_remain_separate(self):
        rows = [self.row(s, 1, valid=(s != STREAMS[0])) for s in STREAMS]
        rows.append(self.row(STREAMS[0], 20, "retry"))
        result = coverage(rows, START, START + MINUTE)
        self.assertEqual(result["paired"], 0)
        self.assertEqual(result["slots"][0]["streams"][STREAMS[0]]["state"], "invalid")
        self.assertEqual(result["slots"][0]["streams"][STREAMS[0]]["run"], "first")
        self.assertEqual(result["streams"][STREAMS[0]], {
            "valid": 0, "invalid": 1, "missing": 0, "duplicates": 1,
        })
        self.assertTrue(all(result["streams"][s]["valid"] == 1 for s in STREAMS[1:]))

    def test_exact_timestamp_ties_keep_first_input(self):
        rows = [self.row(STREAMS[0], 3, "invalid", False), self.row(STREAMS[0], 3, "valid")]
        self.assertEqual(coverage(rows, START, START + MINUTE)["slots"][0]["streams"][STREAMS[0]]["run"], "invalid")
        self.assertEqual(coverage(rows[::-1], START, START + MINUTE)["slots"][0]["streams"][STREAMS[0]]["run"], "valid")

    def test_utc_offsets_and_half_open_boundaries(self):
        offset = timezone(timedelta(hours=2))
        rows = [
            Observation(STREAMS[0], (START + timedelta(seconds=59)).astimezone(offset), "inside", True),
            self.row(STREAMS[0], -1, "before"),
            self.row(STREAMS[0], 60, "after"),
        ]
        result = coverage(rows, START.astimezone(offset), START + MINUTE)
        self.assertEqual(result["slots"][0]["streams"][STREAMS[0]]["run"], "inside")
        self.assertEqual(result["streams"][STREAMS[0]]["duplicates"], 0)

    def test_full_week_requires_every_stream_in_each_of_10080_minutes(self):
        rows = [
            self.row(stream, minute * 60)
            for minute in range(10080) for stream in STREAMS
        ]
        complete = coverage(rows, START, START + 10080 * MINUTE)
        self.assertEqual((complete["expected"], complete["paired"]), (10080, 10080))
        rows.pop()
        incomplete = coverage(rows, START, START + 10080 * MINUTE)
        self.assertEqual(incomplete["paired"], 10079)
        self.assertEqual(incomplete["streams"][STREAMS[-1]]["missing"], 1)

    def test_bad_inputs_fail_closed(self):
        for start, end in [
            (START.replace(tzinfo=None), START + MINUTE),
            (START + timedelta(seconds=1), START + MINUTE),
            (START, START),
        ]:
            with self.subTest(start=start, end=end), self.assertRaises(ValueError):
                coverage([], start, end)
        for row in [
            Observation("unknown", START, "run", True),
            Observation(STREAMS[0], START.replace(tzinfo=None), "run", True),
            Observation(STREAMS[0], START, "", True),
            Observation(STREAMS[0], START, "run", 1),
        ]:
            with self.subTest(row=row), self.assertRaises(ValueError):
                coverage([row], START, START + MINUTE)


if __name__ == "__main__":
    unittest.main()
