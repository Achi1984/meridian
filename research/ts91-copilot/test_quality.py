import unittest

from quality import DEADLINE, INSTRUMENTS, SLOT, QualityLedger


def quality(rows, start, stop):
    return QualityLedger().seal(rows, start, stop, stop)


def run(start=0, source="schedule", received=None):
    if received is None:
        received = start + 3
    return {
        "start": start,
        "source": source,
        "observations": {
            instrument: {
                "usable": True,
                "raw": {
                    "instrument": instrument,
                    "started": start,
                    "request": start + 1,
                    "book": {"ts": str(start + 2)},
                    "received": received,
                },
            }
            for instrument in INSTRUMENTS
        },
    }


class QualityTests(unittest.TestCase):
    def test_deadline_is_per_instrument_and_inclusive(self):
        row = run(received=DEADLINE)
        row["observations"][INSTRUMENTS[1]]["raw"]["received"] += 1
        result = quality([row], 0, SLOT)["slots"][0]["instruments"]
        self.assertEqual(result, {INSTRUMENTS[0]: "usable", INSTRUMENTS[1]: "late"})

    def test_missing_and_late_runs_never_become_zero_returns(self):
        row = run(SLOT + DEADLINE + 1)
        row["observations"].pop(INSTRUMENTS[1])
        slots = quality([row], 0, 2 * SLOT)["slots"]
        self.assertEqual(slots[0]["instruments"], dict.fromkeys(INSTRUMENTS, "missing"))
        self.assertEqual(slots[SLOT]["instruments"], {INSTRUMENTS[0]: "late", INSTRUMENTS[1]: "missing"})
        self.assertNotIn("return", slots[SLOT])

    def test_invalid_order_and_measurement_are_not_reception(self):
        for field, value in (("started", -1), ("request", -1), ("received", 1)):
            with self.subTest(field=field):
                row = run()
                row["observations"][INSTRUMENTS[0]]["raw"][field] = value
                self.assertEqual(quality([row], 0, SLOT)["slots"][0]["instruments"][INSTRUMENTS[0]], "invalid_order")
        for timestamp in ("invalid", "9" * 5000):
            with self.subTest(timestamp=timestamp[:10]):
                row = run()
                row["observations"][INSTRUMENTS[0]]["raw"]["book"]["ts"] = timestamp
                self.assertEqual(quality([row], 0, SLOT)["slots"][0]["instruments"][INSTRUMENTS[0]], "missing")

    def test_first_scheduled_run_wins_even_if_duplicate_would_repair(self):
        first = run(10)
        first["observations"][INSTRUMENTS[0]] = {"gap": "error"}
        result = quality([run(20), first, run(30), run(0, "manual"), run(1, "push")], 0, SLOT)
        self.assertEqual((result["duplicates"], result["other_runs"]), (2, 2))
        self.assertEqual(result["slots"][0]["run_start"], 10)
        self.assertEqual(result["slots"][0]["instruments"][INSTRUMENTS[0]], "missing")

    def test_equal_start_duplicates_are_ambiguous_regardless_of_order(self):
        first = run(10)
        first["observations"][INSTRUMENTS[0]] = {"gap": "error"}
        for rows in ([first, run(10)], [run(10), first]):
            result = quality(rows, 0, SLOT)
            self.assertEqual(result["duplicates"], 1)
            self.assertEqual(result["slots"][0]["instruments"], dict.fromkeys(INSTRUMENTS, "ambiguous_duplicate"))

    def test_sealed_slots_cannot_be_upgraded_or_mutated(self):
        ledger = QualityLedger()
        with self.assertRaises(ValueError):
            ledger.seal([], 0, SLOT, DEADLINE - 1)
        first = ledger.seal([], 0, SLOT, DEADLINE)
        first["slots"][0]["instruments"][INSTRUMENTS[0]] = "usable"
        later = ledger.seal([run()], 0, 2 * SLOT, SLOT + DEADLINE)
        self.assertEqual(later["slots"][0]["instruments"], dict.fromkeys(INSTRUMENTS, "missing"))
        self.assertEqual(later["slots"][SLOT]["instruments"], dict.fromkeys(INSTRUMENTS, "missing"))

    def test_earlier_run_discovered_after_sealing_cannot_replace_owner(self):
        ledger = QualityLedger()
        first = run(10)
        first["observations"][INSTRUMENTS[0]] = {"gap": "error"}
        sealed = ledger.seal([first], 0, SLOT, DEADLINE)["slots"][0]
        later = ledger.seal([first, run(0)], 0, SLOT, SLOT)["slots"][0]
        self.assertEqual(later, sealed)

    def test_receipt_not_yet_observed_cannot_be_used_retroactively(self):
        ledger = QualityLedger()
        row = run(received=DEADLINE + 1)
        first = ledger.seal([row], 0, SLOT, DEADLINE)["slots"][0]
        self.assertEqual(first["instruments"], dict.fromkeys(INSTRUMENTS, "missing"))
        self.assertEqual(ledger.seal([row], 0, SLOT, SLOT)["slots"][0], first)

    def test_missing_or_unusable_fields_fail_closed(self):
        for raw in (None, {}, {"instrument": INSTRUMENTS[1]}):
            with self.subTest(raw=raw):
                row = run()
                row["observations"][INSTRUMENTS[0]]["raw"] = raw
                self.assertEqual(quality([row], 0, SLOT)["slots"][0]["instruments"][INSTRUMENTS[0]], "missing")
        row = run()
        row["observations"][INSTRUMENTS[0]]["usable"] = 1
        self.assertEqual(quality([row], 0, SLOT)["slots"][0]["instruments"][INSTRUMENTS[0]], "missing")

    def test_range_and_run_validation(self):
        for start, stop in ((1, SLOT), (0, SLOT + 1), (0, 0), (False, SLOT)):
            with self.subTest(start=start, stop=stop), self.assertRaises(ValueError):
                quality([], start, stop)
        for row in ({}, {"start": True, "source": "schedule"}, {"start": 0}):
            with self.subTest(row=row), self.assertRaises(ValueError):
                quality([row], 0, SLOT)

    def test_half_open_range_and_unaligned_manual_runs(self):
        result = quality([run(-1), run(SLOT), run(5, "manual")], 0, SLOT)
        self.assertEqual(result["other_runs"], 1)
        self.assertIsNone(result["slots"][0]["run_start"])


if __name__ == "__main__":
    unittest.main()
