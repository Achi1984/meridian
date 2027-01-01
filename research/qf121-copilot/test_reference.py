import unittest
from dataclasses import replace

from reference import MINUTE, Journal, Observation, Position, Warning, audit

M = MINUTE
BAR = 1_800_000_000_000
POSITION = Position("WLD", BAR - 30 * M, 1, 50.0, 2.0)
WARNING = Warning(BAR, POSITION, "stop")


def observation(minute, warnings=(), **changes):
    slot = BAR + minute * M
    return replace(Observation(slot, slot + 1, "1-1", slot + 5, "WLD", tuple(warnings)),
                   **changes)


def journal(**changes):
    return replace(Journal(POSITION, BAR + 45 * M), **changes)


def decision(rows, records=()):
    return audit(rows, records)["decisions"][0]


class ReferenceTests(unittest.TestCase):
    def test_first_warning_and_duplicates_not_later_improved(self):
        first = observation(1, [WARNING])
        later = observation(2, [replace(WARNING, reason="target")])
        result = audit([later, first, observation(0), first], [
            journal(exit_bar=BAR, reason="target", exit_reported_at=BAR + 31 * M)
        ])
        self.assertEqual(result["duplicate_rows"], 1)
        self.assertEqual(result["repeat_warnings"], 1)
        self.assertEqual(result["decisions"][0]["first_received"], BAR + M + 5)
        self.assertEqual(result["decisions"][0]["reason"], "stop")
        self.assertEqual(result["decisions"][0]["status"], "reason_changed")

    def test_first_started_sample_wins_even_if_gap(self):
        gap = observation(0, gap=True)
        later = observation(0, started=BAR + 2, received=BAR + 6, source="2-1")
        result = audit([later, observation(1, [WARNING]), gap], [])
        self.assertEqual(result["duplicate_rows"], 1)
        self.assertEqual(result["decisions"][0]["status"], "gap_before_warning")
        self.assertEqual(result["decisions"][0]["missing"], [BAR])

    def test_discarded_later_sample_cannot_add_a_warning(self):
        first = observation(0)
        later = observation(0, [WARNING], started=BAR + 2, received=BAR + 6, source="2-1")
        result = audit([later, first], [])
        self.assertEqual(result["decisions"], [])
        self.assertEqual(result["duplicate_rows"], 1)

    def test_missing_minute_and_explicit_gap_are_not_false_alarms(self):
        evidence = journal(through=BAR + 31 * M)
        for rows, missing in (
            ([observation(1, [WARNING])], [BAR]),
            ([observation(0, gap=True), observation(1, [WARNING])], [BAR]),
            ([observation(0), observation(2, [WARNING])], [BAR + M]),
        ):
            with self.subTest(rows=rows):
                result = decision(rows, [evidence])
                self.assertEqual(result["status"], "gap_before_warning")
                self.assertEqual(result["missing"], missing)

    def test_false_alarm_requires_same_position_after_bar(self):
        rows = [observation(0), observation(1, [WARNING])]
        for through, expected in ((None, "open"), (BAR + 30 * M, "open"),
                                  (BAR + 30 * M + 1, "false_alarm")):
            with self.subTest(through=through):
                self.assertEqual(decision(rows, [journal(through=through)])["status"], expected)
        for other in (replace(POSITION, side=-1), replace(POSITION, entry=51),
                      replace(POSITION, qty=3), replace(POSITION, start=POSITION.start - M)):
            self.assertEqual(decision(rows, [journal(position=other, through=BAR + 31 * M)])["status"],
                             "open")
        self.assertEqual(decision(rows)["status"], "open")

    def test_exit_in_same_candle_and_late_receipt(self):
        rows = [observation(0), observation(1, [WARNING])]
        record = journal(exit_bar=BAR, reason="stop", exit_reported_at=BAR + 31 * M)
        result = decision(rows, [record])
        self.assertEqual((result["status"], result["receipt"]), ("confirmed", "after_warning"))
        result = decision(rows, [replace(record, reason="target")])
        self.assertEqual((result["status"], result["receipt"]), ("reason_changed", "after_warning"))
        result = decision(rows, [replace(record, exit_reported_at=None)])
        self.assertEqual((result["status"], result["receipt"]), ("confirmed", None))
        result = decision(rows, [replace(record, position=replace(POSITION, entry=51))])
        self.assertEqual((result["status"], result["receipt"]), ("open", None))

    def test_exit_before_warning_is_not_an_open_position(self):
        rows = [observation(0), observation(1, [WARNING])]
        record = journal(exit_bar=BAR - 30 * M, reason="time",
                         exit_reported_at=BAR)
        self.assertEqual(decision(rows, [record])["status"], "warning_after_exit")

    def test_late_warning_does_not_change_confirmation(self):
        rows = [observation(i) for i in range(32)]
        rows[-1] = observation(31, [WARNING])
        result = decision(rows, [journal(exit_bar=BAR, reason="stop", exit_reported_at=BAR + 31 * M)])
        self.assertEqual((result["status"], result["receipt"]), ("confirmed", "before_or_equal"))

    def test_later_exit_without_witness_remains_open(self):
        rows = [observation(0), observation(1, [WARNING])]
        later_exit = journal(recorded_at=BAR + 90 * M, exit_bar=BAR + 60 * M,
                             reason="time", exit_reported_at=BAR + 90 * M)
        self.assertEqual(decision(rows, [later_exit])["status"], "open")
        self.assertEqual(decision(rows, [replace(later_exit, through=BAR + 31 * M)])["status"],
                         "false_alarm")

    def test_arm_specific_candle_length(self):
        p = Position("ALGO-120", BAR - 15 * M, 1, 1.0, 10.0)
        w = Warning(BAR, p, "time")
        rows = [observation(0, arm=p.arm), observation(1, [w], arm=p.arm)]
        record = Journal(p, BAR + 16 * M, through=BAR + 15 * M)
        self.assertEqual(decision(rows, [record])["status"], "open")
        self.assertEqual(decision(rows, [replace(record, through=BAR + 15 * M + 1)])["status"],
                         "false_alarm")

    def test_conflicting_duplicates_and_journal_are_rejected(self):
        row = observation(0)
        with self.assertRaises(ValueError):
            audit([row, replace(row, gap=True)], [])
        with self.assertRaises(ValueError):
            audit([], [journal(), journal()])
        with self.assertRaises(ValueError):
            audit([], [journal(recorded_at=BAR + M, through=BAR + 31 * M)])
        with self.assertRaises(ValueError):
            audit([], [journal(exit_bar=BAR, reason="stop", through=BAR)])
        with self.assertRaises(ValueError):
            audit([], [journal(exit_bar=BAR + 60 * M, reason="stop")])
        with self.assertRaises(ValueError):
            audit([], [journal(exit_bar=BAR, reason="stop", exit_reported_at=BAR + M)])
        with self.assertRaises(ValueError):
            audit([], [journal(recorded_at=BAR + M, exit_bar=BAR, reason="stop")])
        with self.assertRaises(ValueError):
            audit([observation(0, [WARNING, WARNING])], [])
        other = replace(WARNING, position=replace(POSITION, start=POSITION.start - M))
        with self.assertRaises(ValueError):
            audit([observation(0, [WARNING]), observation(1, [other])], [])


if __name__ == "__main__":
    unittest.main()
