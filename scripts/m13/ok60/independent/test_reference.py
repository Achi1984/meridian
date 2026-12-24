import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reference import entry, exit_short  # noqa: E402


def flat(n=7200, o=100.0, h=100.0):
    return [[o, h] for _ in range(n)]


class EntryTest(unittest.TestCase):
    def test_utc(self):
        self.assertEqual(entry("2026-01-01T00:00:00+00:00"), "2026-01-08")
        self.assertEqual(entry("2026-01-01T12:00:00Z"), "2026-01-08")

    def test_offset_wechselt_tag(self):
        self.assertEqual(entry("2026-01-01T01:00:00+02:00"), "2026-01-07")
        self.assertEqual(entry("2026-01-01T23:30:00-02:00"), "2026-01-09")

    def test_monatsende(self):
        self.assertEqual(entry("2026-12-28T10:00:00+00:00"), "2027-01-04")

    def test_ohne_zone(self):
        with self.assertRaises(ValueError):
            entry("2026-01-01T00:00:00")


class ExitTest(unittest.TestCase):
    def test_zeit(self):
        self.assertEqual(exit_short(flat(), 105.0), (7200, 105.0, "time"))

    def test_stop_schwelle(self):
        b = flat()
        b[9][1] = 110.5
        m, p, k = exit_short(b, 100.0)
        self.assertEqual((m, k), (10, "stop"))
        self.assertAlmostEqual(p, 110.0, places=9)

    def test_open_gap(self):
        b = flat()
        b[4] = [115.0, 116.0]
        self.assertEqual(exit_short(b, 100.0), (5, 115.0, "stop"))

    def test_folgeopen(self):
        b = flat()
        b[4] = [100.0, 111.0]
        b[5] = [120.0, 120.0]
        self.assertEqual(exit_short(b, 100.0), (5, 120.0, "stop"))

    def test_letzte_minute_final(self):
        b = flat()
        b[-1][1] = 112.0
        self.assertEqual(exit_short(b, 130.0), (7200, 130.0, "stop"))

    def test_toleranz(self):
        b = flat()
        b[2][1] = 110.0 * (1 - 5e-14)
        self.assertEqual(exit_short(b, 100.0)[0::2], (3, "stop"))
        b = flat()
        b[2][1] = 110.0 * (1 - 5e-13)
        self.assertEqual(exit_short(b, 100.0)[2], "time")

    def test_erstes_ereignis(self):
        b = flat()
        b[3][1] = 111.0
        b[8][1] = 150.0
        self.assertEqual(exit_short(b, 100.0)[0], 4)

    def test_eingabe(self):
        with self.assertRaises(ValueError):
            exit_short(flat(7199), 100.0)
        b = flat()
        b[0][1] = 0.0
        with self.assertRaises(ValueError):
            exit_short(b, 100.0)


if __name__ == "__main__":
    unittest.main()
