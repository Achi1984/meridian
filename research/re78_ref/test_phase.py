import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from phase import targets  # noqa: E402


class PhaseTest(unittest.TestCase):
    def test_laenge_und_vorlauf(self):
        self.assertEqual(targets([], 1), [])
        self.assertEqual(targets([1.0] * 5, 2), [0] * 5)

    def test_aufwaerts_delay(self):
        c = [100.0] * 200 + [101.0, 102.0]
        # Signal erst ab Index 200 (Ausbruch, über 200er Mittel)
        self.assertEqual(targets(c, 1)[200:], [0, 1])
        self.assertEqual(targets(c, 2)[200:], [0, 0])
        self.assertEqual(sum(targets(c + [103.0], 2)), 1)

    def test_kein_signal_vor_200_schluessen(self):
        c = [float(i + 1) for i in range(150)]
        self.assertEqual(targets(c, 1), [0] * 150)

    def test_gleichstand_kein_ausbruch(self):
        self.assertEqual(targets([100.0] * 260, 1), [0] * 260)

    def test_ausstieg_unter_10er_tief(self):
        c = [100.0] * 200 + [101.0, 102.0, 103.0, 99.5]
        # 99.5 < Minimum der vorigen 10 (100.0) -> aus
        self.assertEqual(targets(c, 1)[200:], [0, 1, 1, 1])
        c2 = c + [99.5]
        self.assertEqual(targets(c2, 1)[-2:], [1, 0])

    def test_zustand_wird_fortgefuehrt(self):
        c = [100.0] * 200 + [101.0] + [101.0] * 5
        self.assertEqual(targets(c, 1)[201:], [1] * 5)

    def test_filter_200er_mittel(self):
        c = [200.0] * 100 + [50.0] * 100 + [60.0 + i for i in range(5)]
        # Ausbruch (>20 Tage-Hoch) aber Schluss unter 200er Mittel
        self.assertEqual(sum(targets(c, 1)), 0)

    def test_ungueltig(self):
        with self.assertRaises(ValueError):
            targets([1.0], 3)
        with self.assertRaises(ValueError):
            targets([0.0], 1)


if __name__ == "__main__":
    unittest.main()
