import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reference import independent  # noqa: E402

PREV = {"open": 100.0, "high": 101.0, "low": 99.0, "close": 100.0, "volume": 30.0}


def mk(n=300, **over):
    bars = [dict(open=100.0, high=100.5, low=99.8, close=100.0, volume=10.0) for _ in range(n)]
    for i, v in over.items():
        bars[int(i[1:])].update(v)
    return bars


class ReferenceTest(unittest.TestCase):
    def test_zu_kurz(self):
        with self.assertRaises(ValueError):
            independent(mk(240), PREV)
        independent(mk(241), PREV)

    def test_mfe_mae_peak_trough(self):
        r = independent(mk(i7={"high": 110.0}, i9={"low": 90.0}, i239={"high": 110.0}), PREV)
        self.assertAlmostEqual(r["mfe"], 0.10)
        self.assertAlmostEqual(r["mae"], -0.10)
        self.assertEqual(r["peak"], 8)    # erstes Vorkommen, 1-basiert
        self.assertEqual(r["trough"], 10)

    def test_ausserhalb_fenster_ignoriert(self):
        r = independent(mk(i240={"high": 200.0, "low": 1.0}), PREV)
        self.assertAlmostEqual(r["mfe"], 0.005)
        self.assertAlmostEqual(r["mae"], -0.002)

    def test_peak_letzte_minute(self):
        r = independent(mk(i239={"high": 120.0}), PREV)
        self.assertEqual(r["peak"], 240)

    def test_up_und_recover(self):
        r = independent(mk(i4={"close": 100.1}), PREV)
        self.assertTrue(r["up"])
        self.assertTrue(r["recover"])  # low 99.8 < open0
        r = independent(mk(i4={"close": 100.1, "low": 100.0}, i0={"low": 100.0},
                           i1={"low": 100.0}, i2={"low": 100.0}, i3={"low": 100.0}), PREV)
        self.assertTrue(r["up"])
        self.assertFalse(r["recover"])
        r = independent(mk(i4={"close": 100.0}), PREV)
        self.assertFalse(r["up"])
        self.assertFalse(r["recover"])

    def test_upper_schwelle_inklusive(self):
        # Spanne 0..4 -> low 96, high 100 => Schwelle 99
        inner = {"low": 98.0, "high": 100.0}
        b = mk(i0={"low": 96.0, "high": 100.0}, i1=inner, i2=inner, i3=inner, i4={"close": 99.0, "low": 98.0, "high": 99.5})
        self.assertTrue(independent(b, PREV)["upper"])
        b[4]["close"] = 98.99
        self.assertFalse(independent(b, PREV)["upper"])

    def test_upper_spanne_null(self):
        flat = dict(open=100.0, high=100.0, low=100.0, close=100.0, volume=10.0)
        b = mk(i0=flat, i1=flat, i2=flat, i3=flat, i4=flat)
        self.assertFalse(independent(b, PREV)["upper"])

    def test_volume_strikt(self):
        # Summe 50 vs prev/3 = 10 -> True; Gleichheit -> False
        self.assertTrue(independent(mk(), PREV)["volume"])
        self.assertFalse(independent(mk(), dict(PREV, volume=150.0))["volume"])
        self.assertTrue(independent(mk(), dict(PREV, volume=149.0))["volume"])

    def test_fail(self):
        self.assertFalse(independent(mk(i4={"close": 99.0}), PREV)["fail"])
        self.assertTrue(independent(mk(i4={"close": 98.9}), PREV)["fail"])

    def test_fills(self):
        # Limits 99.5 und 99.0
        r = independent(mk(i2={"low": 99.4}), PREV)
        self.assertEqual(r["fills"], [2, None])
        r = independent(mk(i1={"low": 98.9}), PREV)
        self.assertEqual(r["fills"], [1, 1])

    def test_fills_strikt_und_volumen(self):
        r = independent(mk(i0={"low": 99.5}), PREV)  # nicht strikt darunter
        self.assertEqual(r["fills"], [None, None])
        r = independent(mk(i0={"low": 90.0, "volume": 0.0}, i3={"low": 99.4}), PREV)
        self.assertEqual(r["fills"], [3, None])  # Minute 0 ohne Volumen zählt nicht

    def test_fills_nur_erste_fuenf(self):
        r = independent(mk(i5={"low": 90.0}), PREV)
        self.assertEqual(r["fills"], [None, None])


if __name__ == "__main__":
    unittest.main()
