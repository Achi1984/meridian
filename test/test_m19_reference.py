import importlib.util
import math
import pathlib
import unittest

_p = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "m19_reference" / "reference.py"
_s = importlib.util.spec_from_file_location("m19_reference_reference", _p)
ref = importlib.util.module_from_spec(_s)
_s.loader.exec_module(ref)
settle = ref.settle


class SettleTest(unittest.TestCase):
    def test_long_basic(self):
        g, f, fu, n = settle(1, 2, 0, 100, 100.0, 110.0, [], 10)
        self.assertAlmostEqual(g, 20.0)
        self.assertAlmostEqual(f, 0.001 * 420.0)
        self.assertEqual(fu, 0.0)
        self.assertAlmostEqual(n, 20.0 - 0.42)

    def test_short_basic(self):
        g, f, fu, n = settle(-1, 1, 0, 10, 100.0, 90.0, [], 5)
        self.assertAlmostEqual(g, 10.0)
        self.assertAlmostEqual(f, 0.0005 * 190.0)
        self.assertAlmostEqual(n, g - f)

    def test_funding_sign_and_boundaries(self):
        ev = [(0, 100.0, 0.01), (50, 100.0, 0.01), (100, 100.0, 0.01), (101, 100.0, 0.01)]
        _, _, fl, _ = settle(1, 1, 0, 100, 100.0, 100.0, ev, 0)
        self.assertAlmostEqual(fl, -2.0)  # 50 und 100, nicht 0 und 101
        _, _, fs, n = settle(-1, 1, 0, 100, 100.0, 100.0, ev, 0)
        self.assertAlmostEqual(fs, 2.0)
        self.assertAlmostEqual(n, 2.0)

    def test_negative_rate_pays_long(self):
        _, _, fl, _ = settle(1, 2, 0, 10, 10.0, 10.0, [(5, 10.0, -0.001)], 0)
        self.assertAlmostEqual(fl, 0.02)

    def test_duplicates_rejected_even_outside_window(self):
        with self.assertRaises(ValueError):
            settle(1, 1, 10, 20, 1.0, 1.0, [(5, 1.0, 0.0), (5, 1.0, 0.0)], 0)

    def test_invalid_inputs(self):
        bad = [
            dict(side=0), dict(side=True), dict(qty=0), dict(qty=-1), dict(qty=math.nan),
            dict(entry_px=0), dict(exit_px=math.inf), dict(bps=-1), dict(bps=math.nan),
            dict(entry_ms=10, exit_ms=10), dict(entry_ms=20, exit_ms=10),
            dict(events=[(5, math.nan, 0.0)]), dict(events=[(5, 1.0, math.inf)]),
            dict(events=[(5, 0.0, 0.0)]), dict(events=[(math.nan, 1.0, 0.0)]),
            dict(events=[(5, 1.0)]),
        ]
        base = dict(side=1, qty=1, entry_ms=0, exit_ms=10, entry_px=1.0, exit_px=1.0, events=[], bps=1)
        for change in bad:
            with self.subTest(change=change):
                with self.assertRaises(ValueError):
                    settle(**{**base, **change})


if __name__ == "__main__":
    unittest.main()
