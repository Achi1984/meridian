import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from signal_exit_reference import LOCK_MS, MINUTE_MS, QUARTER_MS, planned_exit

T0 = 1_780_000_000_000 // QUARTER_MS * QUARTER_MS  # Mitte 2026
FULL = [1] * 7


class PlannedExit(unittest.TestCase):
    def term(self, h):
        return T0 + h * MINUTE_MS

    def test_no_conflict_minute_one(self):
        self.assertEqual(planned_exit(T0, 240, [T0], FULL), (False, 1))

    def test_conflict_minute_five(self):
        sig = [T0, self.term(240)]
        self.assertEqual(planned_exit(T0, 240, sig, FULL), (True, 5))

    def test_other_signal_no_conflict(self):
        sig = [T0, self.term(240) + QUARTER_MS]
        self.assertEqual(planned_exit(T0, 240, sig, FULL), (False, 1))

    def test_all_holds(self):
        for h in (240, 300, 360, 420, 480):
            self.assertEqual(planned_exit(T0, h, [T0, self.term(h)], FULL), (True, 5))

    def test_zero_volume_next_positive(self):
        self.assertEqual(planned_exit(T0, 300, [T0], [1, 0, 0, 0, 7, 0, 0]), (False, 4))

    def test_conflict_zero_volume_later(self):
        sig = [T0, self.term(300)]
        self.assertEqual(planned_exit(T0, 300, sig, [1, 1, 1, 1, 1, 0, 3]), (True, 6))

    def test_earlier_volume_ignored(self):
        self.assertEqual(planned_exit(T0, 300, [T0], [9, 0, 0, 0, 0, 0, 0]), (False, None))

    def test_unknown(self):
        sig = [T0, self.term(240)]
        self.assertEqual(planned_exit(T0, 240, sig, [5, 5, 5, 5, 5, 0, 0]), (True, None))

    def test_invalid_input(self):
        for args in [(T0 + 1, 240, [T0 + 1], FULL), (T0, 200, [T0], FULL),
                     (T0, 240, [T0, T0], FULL), (T0, 240, [T0 + QUARTER_MS], FULL),
                     (T0, 240, [T0], [1] * 6), (T0, 240, [T0], [1, 1, 1, 1, 1, 1, -1])]:
            with self.assertRaises(ValueError):
                planned_exit(*args)

    def test_lock_boundary(self):
        # 2027-01-01 00:00 Wien = 2026-12-31 23:00 UTC
        self.assertEqual(LOCK_MS, 1_798_758_000_000)
        t = LOCK_MS - 240 * MINUTE_MS  # Termin exakt an der Sperre
        with self.assertRaises(ValueError):
            planned_exit(t, 240, [t], FULL)
        # Letzter Termin davor (Raster): Fenster bis Minute 6 liegt vor der Sperre
        t = LOCK_MS - 240 * MINUTE_MS - QUARTER_MS
        self.assertEqual(planned_exit(t, 240, [t], FULL), (False, 1))

    def test_lock_signal_in_list(self):
        with self.assertRaises(ValueError):
            planned_exit(T0, 240, [T0, LOCK_MS], FULL)


if __name__ == "__main__":
    unittest.main()
