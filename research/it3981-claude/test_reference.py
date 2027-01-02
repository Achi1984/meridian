import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reference import classify, N  # noqa: E402


def flat(v=10000):
    return [v] * N


def ramp(start, step):
    return [start + step * i for i in range(N)]


class ClassifyTest(unittest.TestCase):
    def test_validation(self):
        for bad in (flat()[:-1], flat() + [1], tuple(flat()), None):
            with self.assertRaises((TypeError, ValueError)):
                classify(bad)
        with self.assertRaises(TypeError):
            classify([True] * N)
        with self.assertRaises(TypeError):
            classify([100.0] * N)
        with self.assertRaises(ValueError):
            classify([0] + [100] * (N - 1))
        with self.assertRaises(ValueError):
            classify([-5] + [100] * (N - 1))

    def test_flat_is_unten_minus_range(self):
        # Kurs == SMA (nicht strikt darüber), SMA == SMA (nicht strikt höher)
        self.assertEqual(classify(flat()), ("unten-", "range"))

    def test_up(self):
        # Gleichmäßiger Anstieg: Netto = Pfad -> kein range
        self.assertEqual(classify(ramp(10000, 100)), ("oben+", "up"))

    def test_down(self):
        # Fallender Trend, langsam (<10 % in 7 Tagen)
        self.assertEqual(classify(ramp(100000, -100)), ("unten-", "down"))

    def test_recovery_and_correction(self):
        # hoch, dann Rückgang unter SMA-Anstieg -> oben-/unten+ Konstruktionen
        p = [10000] * 28 + [20000] * 200     # SMA jetzt 20000, vorher 10000+
        # SMA vorher: erste 200 = 28*10000 + 172*20000 ; jetzt 200*20000 -> steigt
        p[-1] = 19999
        self.assertEqual(classify(p), ("unten+", "correction"))
        p2 = [20000] * 28 + [10000] * 200    # SMA fällt
        p2[-1] = 10001
        p2[-21:-1] = [10000 + (i % 2) * 0 for i in range(20)]
        # Netto 1 vs Pfad 1 -> 100 % -> kein range; Kurs 10001 über SMA 10000
        self.assertEqual(classify(p2), ("oben-", "recovery"))
        p3 = [10000] * 28 + [20000] * 200
        p3[-1] = 19000
        p3[-2] = 19000 + 0
        # Rückgang zum Hoch 5 %, Netto 1000 von Pfad 1000 -> correction
        self.assertEqual(classify(p3), ("unten+", "correction"))

    def test_sma_strict_boundaries(self):
        # Letzter Kurs exakt = SMA200 -> unten
        p = flat(10000)
        self.assertEqual(classify(p)[0][:5], "unten")
        p[-1] = 10001   # SMA = (199*10000+10001)/200 < 10001 -> oben
        self.assertTrue(classify(p)[0].startswith("oben"))
        # Summen-Gleichheit SMA vs SMA vor 28 Tagen -> '-'
        self.assertTrue(classify(flat())[0].endswith("-"))
        # SMA strikt höher um minimale Summe -> '+'
        q = flat(10000)
        q[-1] = 10001  # Summe jetzt +1 gegenüber früher
        self.assertTrue(classify(q)[0].endswith("+"))

    def test_stress_threshold(self):
        # Hoch 10000 innerhalb 7 Tagen, Schluss genau 9000 (=10 %) -> stress
        p = flat(10000)
        p[-1] = 9000
        self.assertEqual(classify(p)[1], "stress")
        p[-1] = 9001   # knapp unter 10 %
        self.assertNotEqual(classify(p)[1], "stress")

    def test_stress_window_is_7_days_inclusive(self):
        p = flat(10000)
        p[-7] = 20000   # liegt im Fenster (letzte 7 inkl. letzter)
        p[-1] = 18000   # 10 % unter 20000
        self.assertEqual(classify(p)[1], "stress")
        p = flat(10000)
        p[-8] = 20000   # außerhalb des Fensters
        p[-1] = 10000
        self.assertNotEqual(classify(p)[1], "stress")

    def test_stress_priority_over_range(self):
        # Flach, dann letzter Tag -10 %: Netto 1000 von Pfad 1000 -> kein range,
        # aber Konstruktion mit range-Bedingung: Hin und zurück
        p = flat(10000)
        p[-3] = 10000
        p[-2] = 11112
        p[-1] = 10000    # Rückgang 10,0008 % vom Hoch 11112 -> stress; Netto 0 -> range-fähig
        self.assertEqual(classify(p)[1], "stress")

    def test_range_threshold(self):
        # Pfad 5 * Netto genau: Netto 1000, Pfad 5000 -> range (<=)
        p = flat(10000)
        w = p[-21:]
        w[0] = 10000
        # 20 Intervalle: Pfad 5000 = Hub hoch 2000 und runter... Netto 1000
        vals = [10000, 11500, 10000, 11500, 10000, 11500, 10000, 11500, 10000,
                11500, 10000, 11500, 10000, 11500, 10000, 11500, 10000, 11500,
                10000, 11500, 11000]
        # Pfad: 19 Intervalle * 1500 + 500 = 29000; Netto 1000 -> range
        p[-21:] = vals
        self.assertEqual(classify(p)[1], "range")

    def test_range_exact_and_just_over(self):
        base = flat(10000)
        # 19 flache Intervalle, ein Intervall Bewegung: Netto == Pfad -> kein range
        p = list(base)
        p[-1] = 10500
        self.assertNotEqual(classify(p)[1], "range")
        # Netto genau 20 % des Pfads: Pfad 5*Netto
        # Bewegung +1000, dann -400.. Netto 600? einfacher: +1000 dann -?:
        # Schritte: +1500, -1000 -> Netto 500? Pfad 2500 -> 20 % -> range
        p = list(base)
        p[-2] = 11500
        p[-1] = 10500
        # Spitze 11500, Schluss 10500 -> -8,7 % kein stress
        self.assertEqual(classify(p)[1], "range")
        # knapp darüber: Netto 501 vs Pfad 2501 -> 501*5=2505 > 2501 -> kein range
        p[-1] = 10501
        self.assertNotEqual(classify(p)[1], "range")

    def test_range_window_is_20_intervals(self):
        # Bewegung genau vor dem 21. letzten Kurs zählt nicht
        p = flat(10000)
        p[-22] = 15000   # außerhalb der 21 Kurse; p[-21] = 10000
        self.assertEqual(classify(p)[1], "range")


if __name__ == "__main__":
    unittest.main()
