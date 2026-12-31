import json
import unittest
from datetime import datetime, timedelta, timezone

from grid_reference import STEP, Sample, build_grid


START = datetime(2026, 12, 31, 23, 45, tzinfo=timezone.utc)


def sample(symbol, index, *, observed_delay=0, received_delay=0, bid=99, ask=101):
    slot = START + index * STEP
    return Sample(symbol, slot, slot + timedelta(seconds=observed_delay),
                  slot + timedelta(seconds=received_delay), bid, ask)


def grid(samples, slots=3, lateness=10):
    return build_grid(START, START + slots * STEP, samples,
                      max_lateness=timedelta(seconds=lateness))


class GridReferenceTests(unittest.TestCase):
    def test_utc_grid_gaps_and_no_return_across_missing_slot(self):
        rows = grid([sample("ALGO", 0), sample("ALGO", 2),
                     sample("WLD", 0), sample("WLD", 1, bid=109, ask=111)])
        self.assertEqual([row["slot"] for row in rows[::2]], [
            "2026-12-31T23:45:00+00:00", "2027-01-01T00:00:00+00:00",
            "2027-01-01T00:15:00+00:00"])
        self.assertEqual([row["status"] for row in rows],
                         ["ok", "ok", "missing", "ok", "ok", "missing"])
        self.assertIsNone(rows[4]["return"])
        self.assertAlmostEqual(rows[3]["return"], 0.1)
        self.assertIsNone(rows[5]["return"])
        self.assertIn('"return": null', json.dumps(rows, allow_nan=False))

    def test_true_zero_return_is_not_a_gap(self):
        rows = grid([sample("ALGO", 0), sample("ALGO", 1)], slots=2)
        self.assertIsNone(rows[0]["return"])
        self.assertEqual(rows[2]["return"], 0.0)
        self.assertIsNone(rows[3]["return"])

    def test_late_exchange_and_receipt_times_and_inclusive_deadline(self):
        rows = grid([sample("ALGO", 0, observed_delay=10, received_delay=10),
                     sample("WLD", 0, observed_delay=11, received_delay=11),
                     sample("ALGO", 1, received_delay=11),
                     sample("WLD", 1, observed_delay=1, received_delay=0)])
        self.assertEqual([row["status"] for row in rows[:4]],
                         ["ok", "late", "late", "invalid_time"])
        self.assertTrue(all(row["return"] is None for row in rows))

    def test_duplicates_invalidate_slot_even_if_one_arrives_late(self):
        valid = sample("ALGO", 1)
        late = sample("ALGO", 1, received_delay=11)
        for duplicate_order in ([valid, late], [late, valid]):
            rows = grid([sample("ALGO", 0), *duplicate_order, sample("ALGO", 2)])
            self.assertEqual(rows[2]["status"], "duplicate")
            self.assertIsNone(rows[2]["midpoint"])
            self.assertIsNone(rows[2]["return"])
            self.assertIsNone(rows[4]["return"])

    def test_invalid_books_never_produce_a_midpoint(self):
        for bid, ask in [(0, 1), (2, 1), (float("nan"), 1),
                         (1, float("inf")), (True, 1), (1, 10**400)]:
            with self.subTest(bid=bid, ask=ask):
                row = grid([sample("ALGO", 0, bid=bid, ask=ask)], slots=1)[0]
                self.assertEqual(row["status"], "invalid_book")
                self.assertIsNone(row["return"])

    def test_tiny_midpoints_and_unrepresentable_return(self):
        tiny = 5e-324
        rows = grid([sample("ALGO", 0, bid=tiny, ask=tiny),
                     sample("ALGO", 1, bid=1e308, ask=1e308)], slots=2)
        self.assertEqual(rows[0]["midpoint"], tiny)
        self.assertIsNone(rows[2]["return"])
        json.dumps(rows, allow_nan=False)

    def test_rejects_bad_windows_slots_and_naive_times(self):
        with self.assertRaises(ValueError):
            build_grid(START.replace(tzinfo=None), START + STEP, [], max_lateness=timedelta())
        with self.assertRaises(ValueError):
            build_grid(START + timedelta(seconds=1), START + STEP, [], max_lateness=timedelta())
        with self.assertRaises(ValueError):
            build_grid(START, START, [], max_lateness=timedelta())
        for lateness in (timedelta(seconds=-1), STEP):
            with self.assertRaises(ValueError):
                build_grid(START, START + STEP, [], max_lateness=lateness)
        for bad in (sample("BTC", 0), sample("ALGO", 1),
                    Sample("ALGO", START + timedelta(seconds=1), START, START, 1, 1)):
            with self.assertRaises(ValueError):
                grid([bad], slots=1)

    def test_offsets_are_normalized_to_utc(self):
        offset = timezone(timedelta(hours=1))
        local = START.astimezone(offset)
        rows = build_grid(local, local + STEP,
                          [Sample("ALGO", local, local, local, 1, 1)],
                          max_lateness=timedelta())
        self.assertEqual(rows[0]["slot"], START.isoformat())
        self.assertEqual(rows[0]["status"], "ok")


if __name__ == "__main__":
    unittest.main()
