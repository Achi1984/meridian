import unittest
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

from session_gaps import Bar, Session, check_sessions


NY = ZoneInfo("America/New_York")


def session(day, close=time(16)):
    return Session(date.fromisoformat(day), close)


def bars_for(s, opening=101, closing=102):
    current = datetime.combine(s.day, time(9, 30), NY)
    end = datetime.combine(s.day, s.close, NY)
    bars = []
    while current < end:
        bars.append(Bar(current.astimezone(timezone.utc), opening, closing))
        current += timedelta(minutes=5)
    return bars


class SessionGapsTest(unittest.TestCase):
    def setUp(self):
        self.friday = session("2024-03-08")
        self.monday = session("2024-03-11")
        self.calendar = [self.friday, self.monday]
        self.bars = bars_for(self.friday, 100, 100) + bars_for(self.monday)

    def test_weekend_dst_and_signals(self):
        first, second = check_sessions(self.calendar, self.bars)
        self.assertIn("previous_close_unproven", first.reasons)
        self.assertEqual(second.reasons, ())
        self.assertEqual(second.previous_close, 100)
        self.assertTrue(second.positive_gap)
        self.assertTrue(second.positive_first_block)

    def test_control_is_independent_of_gap(self):
        bars = bars_for(self.friday, 100, 105) + bars_for(self.monday, 101, 102)
        result = check_sessions(self.calendar, bars)[1]
        self.assertFalse(result.positive_gap)
        self.assertTrue(result.positive_first_block)

    def test_equal_prices_are_not_positive(self):
        bars = bars_for(self.friday, 100, 100) + bars_for(self.monday, 100, 100)
        result = check_sessions(self.calendar, bars)[1]
        self.assertFalse(result.positive_gap)
        self.assertFalse(result.positive_first_block)

    def test_holiday_uses_previous_scheduled_session(self):
        wednesday = session("2024-07-03", time(13))
        friday = session("2024-07-05")
        result = check_sessions([wednesday, friday],
                                bars_for(wednesday, 100, 99) + bars_for(friday))[1]
        self.assertEqual(result.reasons, ())
        self.assertEqual(result.previous_close, 99)

    def test_previous_close_does_not_require_entire_previous_day(self):
        prior_close = bars_for(self.friday)[-1:]
        result = check_sessions(self.calendar, prior_close + bars_for(self.monday))[1]
        self.assertEqual(result.reasons, ())

    def test_missing_signal_entry_or_exit_bar_excludes_day(self):
        for missing in (time(9, 30), time(9, 55), time(10, 15), time(15, 45)):
            with self.subTest(missing=missing):
                current = [bar for bar in bars_for(self.monday)
                           if bar.timestamp.astimezone(NY).time() != missing]
                result = check_sessions(self.calendar, bars_for(self.friday) + current)[1]
                self.assertIn("incomplete_or_duplicate_bars", result.reasons)

    def test_missing_bar_and_duplicate_do_not_cancel_out(self):
        broken = self.bars[:]
        broken.pop(-10)
        broken.append(broken[-1])
        result = check_sessions(self.calendar, broken)[1]
        self.assertIn("incomplete_or_duplicate_bars", result.reasons)
        self.assertIsNone(result.positive_gap)

    def test_missing_whole_prior_session_never_falls_back(self):
        thursday = session("2024-03-07")
        result = check_sessions([thursday, self.friday, self.monday],
                                bars_for(thursday) + bars_for(self.monday))[-1]
        self.assertIn("previous_close_unproven", result.reasons)
        missing_day = check_sessions([thursday, self.friday, self.monday],
                                     bars_for(thursday) + bars_for(self.monday))[1]
        self.assertIn("incomplete_or_duplicate_bars", missing_day.reasons)

    def test_prior_close_must_be_unique_valid_and_at_actual_close(self):
        for variant in ("missing", "duplicate", "invalid"):
            with self.subTest(variant=variant):
                previous = bars_for(self.friday)
                if variant == "missing":
                    previous.pop()
                elif variant == "duplicate":
                    previous.append(previous[-1])
                else:
                    previous[-1] = Bar(previous[-1].timestamp, 100, float("nan"))
                result = check_sessions(self.calendar, previous + bars_for(self.monday))[1]
                self.assertIn("previous_close_unproven", result.reasons)

    def test_short_session_excluded_but_its_actual_close_can_be_prior(self):
        short = session("2024-11-29", time(13))
        following = session("2024-12-02")
        results = check_sessions([short, following],
                                 bars_for(short, 100, 99) + bars_for(following))
        self.assertIn("short_session", results[0].reasons)
        self.assertEqual(results[1].reasons, ())
        self.assertEqual(results[1].previous_close, 99)

    def test_unexpected_and_invalid_bars_exclude_session(self):
        for bar in (Bar(datetime(2024, 3, 11, 9, 25, tzinfo=NY), 1, 1),
                    Bar(datetime(2024, 3, 11, 10, 1, tzinfo=NY), 1, 1),
                    Bar(datetime(2024, 3, 11, 16, 0, tzinfo=NY), 1, 1),
                    Bar(datetime(2024, 3, 11, 10, 0, tzinfo=NY), 0, 1)):
            with self.subTest(bar=bar):
                self.assertTrue(check_sessions(self.calendar, self.bars + [bar])[1].reasons)

    def test_short_day_mislabeled_as_regular_is_incomplete(self):
        actual = session("2024-11-29", time(13))
        mislabeled = session("2024-11-29")
        result = check_sessions([mislabeled], bars_for(actual))[0]
        self.assertIn("incomplete_or_duplicate_bars", result.reasons)

    def test_invalid_calendar_and_timestamps_rejected(self):
        for calendar in ([self.monday, self.friday],
                         [self.friday, self.friday],
                         [session("2012-12-31")],
                         [session("2026-12-01")],
                         [session("2027-01-04")],
                         [session("2024-03-09")],
                         [session("2024-03-11", time(15, 59))]):
            with self.subTest(calendar=calendar):
                with self.assertRaises(ValueError):
                    check_sessions(calendar, [])
        with self.assertRaises(ValueError):
            check_sessions(self.calendar, [Bar(datetime(2024, 3, 11, 9, 30), 1, 1)])
        with self.assertRaises(ValueError):
            check_sessions([self.friday], bars_for(self.monday))
        self.assertEqual(len(check_sessions([session("2013-01-01"),
                                             session("2026-11-30")], [])), 2)


if __name__ == "__main__":
    unittest.main()
