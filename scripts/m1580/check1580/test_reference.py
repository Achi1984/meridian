import math
import unittest

from scripts.m1580.check1580.reference import extend_long, vol, weight


class VolTest(unittest.TestCase):
    def test_zu_wenig(self):
        self.assertIsNone(vol([100, 101, 102, 103]))
        self.assertIsNotNone(vol([100, 101, 103, 102, 104]))

    def test_ungueltig(self):
        base = [100, 101, 103, 102, 104]
        for bad in (None, float("nan"), float("inf"), 0, -1):
            self.assertIsNone(vol(base + [bad]))

    def test_konstant_ist_none(self):
        self.assertIsNone(vol([100.0] * 10))

    def test_wert(self):
        o = [100, 110, 100, 110, 100]
        r = [math.log(1.1), -math.log(1.1)] * 2
        m = sum(r) / 4
        exp = math.sqrt(sum((x - m) ** 2 for x in r) / 3)
        self.assertAlmostEqual(vol(o), exp)

    def test_nur_letzte_14(self):
        o = [-5] + [100, 101, 103, 102, 104, 103, 105, 104, 106, 105, 107, 106, 108, 107]
        self.assertEqual(len(o[-14:]), 14)
        self.assertIsNotNone(vol(o))


class WeightTest(unittest.TestCase):
    P = [1, 2, 3, 4, 5]

    def test_zu_wenig_vorwerte(self):
        self.assertEqual(weight(2, [1, 2, 3, 4], "vol"), 1.0)
        self.assertEqual(weight(2, [1, 2, 3, 4, None, -1, 0, float("nan")], "vol"), 1.0)

    def test_ungueltiger_value(self):
        for bad in (None, 0, -1, float("inf")):
            self.assertEqual(weight(bad, self.P, "vol"), 1.0)

    def test_vol(self):
        self.assertAlmostEqual(weight(4, self.P, "vol"), 0.75)
        self.assertEqual(weight(1, self.P, "vol"), 1.5)
        self.assertEqual(weight(100, self.P, "vol"), 0.5)

    def test_depth(self):
        self.assertAlmostEqual(weight(2.25 * 3, self.P, "depth"), 1.5)
        self.assertAlmostEqual(weight(3 * 0.81, self.P, "depth"), 0.9)
        self.assertEqual(weight(300, self.P, "depth"), 1.5)
        self.assertEqual(weight(0.01, self.P, "depth"), 0.5)

    def test_ungueltige_prior_entfernt(self):
        self.assertAlmostEqual(weight(3, [None, 1, 2, 3, 4, 5, -2], "vol"), 1.0)

    def test_kind(self):
        with self.assertRaises(ValueError):
            weight(1, self.P, "x")


class ExtendLongTest(unittest.TestCase):
    def opens(self, n_days, v=100.0):
        return [v] * (10 + n_days)

    def test_expiry(self):
        bars = [(100, 101, 99, 100)] * 5
        r = extend_long(90, bars, self.opens(1), 125)
        self.assertEqual(r, (125, 100.0, "expiry"))

    def test_breakeven_erste_stunde(self):
        bars = [(100, 101, 90, 100)] * 5
        self.assertEqual(extend_long(90, bars, self.opens(1), 125), (120, 90, "breakeven"))

    def test_breakeven_gap_unter_entry(self):
        bars = [(100, 101, 101, 100), (85, 86, 84, 85)] + [(100, 101, 100, 100)] * 3
        self.assertEqual(extend_long(90, bars, self.opens(1), 125), (121, 85, "breakeven"))

    def test_channel(self):
        bars = [(100, 101, 99, 100)] * 30
        d = [100.0] * 11 + [99.0]  # Index 11 = Stunde 144
        self.assertEqual(extend_long(90, bars, d, 150), (144, 99.0, "channel"))

    def test_channel_nicht_bei_gleich(self):
        bars = [(100, 101, 99, 100)] * 30
        d = [100.0] * 12
        self.assertEqual(extend_long(90, bars, d, 150), (150, 100.0, "expiry"))

    def test_channel_vor_breakeven_gleiche_stunde(self):
        bars = [(100, 101, 99, 100)] * 24 + [(100, 101, 80, 100)] * 6
        d = [100.0] * 11 + [95.0]
        self.assertEqual(extend_long(90, bars, d, 150), (144, 95.0, "channel"))

    def test_stunde_120_kein_channel(self):
        bars = [(100, 101, 99, 100)] * 3
        d = [100.0] * 10 + [50.0]
        self.assertEqual(extend_long(90, bars, d, 123), (123, 50.0, "expiry"))

    def test_max_hour_120(self):
        self.assertEqual(extend_long(90, [], [100.0] * 11, 120), (120, 100.0, "expiry"))


if __name__ == "__main__":
    unittest.main()
