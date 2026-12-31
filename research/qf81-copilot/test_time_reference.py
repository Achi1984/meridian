import importlib.util
from pathlib import Path
import unittest

from time_reference import MINUTE, Sample, assess


START = 1_800_000_000_000 // MINUTE * MINUTE


def timeline(checkpoint):
    return [
        Sample(t, t + 1, t, t + 1, t + 2)
        for t in range(START, START + (checkpoint + 1) * MINUTE, MINUTE)
    ]


def check(rows, checkpoint, confirmation_at, decision_at, candle_close=None):
    boundary = START + checkpoint * MINUTE
    return assess(rows, START, checkpoint, boundary if candle_close is None else candle_close,
                  confirmation_at, decision_at)


class TimeReferenceTests(unittest.TestCase):
    def test_boundaries_and_outage_immediately_before_each(self):
        for checkpoint in (120, 240, 30):
            with self.subTest(checkpoint=checkpoint):
                rows = timeline(checkpoint)
                boundary = START + checkpoint * MINUTE
                self.assertTrue(check(rows, checkpoint, boundary, boundary + 2))
                self.assertFalse(check(rows[:-2], checkpoint, boundary, boundary + 2))
                self.assertFalse(check(rows[:-2] + rows[-1:], checkpoint, boundary, boundary + 2))

    def test_missing_candle_or_duplicate_does_not_get_filled(self):
        rows = timeline(30)
        boundary = START + 30 * MINUTE
        for incomplete in (rows[:10] + rows[11:], rows[:10] + rows[9:]):
            with self.subTest(length=len(incomplete)):
                self.assertFalse(check(incomplete, 30, boundary, boundary + 2))
        self.assertFalse(assess(rows, START, 30, None, boundary, boundary + 2))
        self.assertFalse(check(rows, 30, boundary, boundary + 2, boundary - MINUTE))

    def test_fresh_mark_does_not_refresh_paper(self):
        rows = timeline(30)
        boundary = START + 30 * MINUTE
        rows[-1] = Sample(boundary, boundary + 1, boundary - 5 * MINUTE + 2, boundary + 1, boundary + 2)
        self.assertTrue(check(rows, 30, boundary, boundary + 2))
        rows[-1] = Sample(boundary, boundary + 1, boundary - 5 * MINUTE + 1, boundary + 1, boundary + 2)
        self.assertFalse(check(rows, 30, boundary, boundary + 2))
        rows[-1] = Sample(boundary, boundary + 1, boundary + 3, boundary + 1, boundary + 2)
        self.assertFalse(check(rows, 30, boundary, boundary + 2))
        rows[-1] = Sample(boundary, boundary + 1, boundary, boundary + 3, boundary + 2)
        self.assertFalse(check(rows, 30, boundary, boundary + 2))

    def test_late_confirmation_and_no_backdating(self):
        for checkpoint in (120, 240, 30):
            with self.subTest(checkpoint=checkpoint):
                rows = timeline(checkpoint)
                boundary = START + checkpoint * MINUTE
                self.assertFalse(check(rows, checkpoint, boundary - 1, boundary + 2))
                self.assertFalse(check(rows, checkpoint, boundary + 10, boundary + 2))
                self.assertTrue(check(rows, checkpoint, boundary + 10, boundary + 10))
                self.assertFalse(check(rows, checkpoint, boundary + MINUTE, boundary + MINUTE))
                self.assertFalse(check(rows, checkpoint, boundary, boundary + 1))

    def test_distinct_minute_and_model_clocks(self):
        rows = timeline(30)
        boundary = START + 30 * MINUTE
        rows[-1] = Sample(boundary, boundary + MINUTE, boundary, boundary + 1, boundary + 2)
        self.assertFalse(check(rows, 30, boundary, boundary + 2))
        rows[-1] = Sample(boundary, boundary + 1, boundary, boundary + 1, boundary - 1)
        self.assertFalse(check(rows, 30, boundary, boundary + 2))

    def test_existing_observer_keeps_paper_timestamp_separate(self):
        path = Path(__file__).resolve().parents[1] / "qf71" / "observe.py"
        spec = importlib.util.spec_from_file_location("qf71_observe", path)
        observer = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(observer)
        minute = START
        rows = {
            key: dict(request=minute, received=minute + 2, asof=minute + 1)
            for key in observer.KEYS
        }
        rows["WLD"]["asof"] = minute + 2 - 5 * MINUTE
        self.assertEqual(observer.assess(minute, rows), [])
        rows["WLD"]["asof"] -= 1
        self.assertIn("WLD:stale", observer.assess(minute, rows))
        self.assertNotIn("WLD:mark:clock", observer.assess(minute, rows))


if __name__ == "__main__":
    unittest.main()
