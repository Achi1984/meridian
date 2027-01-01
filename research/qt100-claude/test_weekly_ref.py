import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from weekly_ref import factors


def brute(werte):
    best, bf = -1e18, 0.0
    for k in range(0, 100001):
        f = k / 100000
        v = sum(math.log(1 + f * r) for r in werte)
        if v > best:
            best, bf = v, f
    return bf


class WeeklyRef(unittest.TestCase):
    def test_leer_und_laenge(self):
        self.assertEqual(factors([]), [])
        self.assertEqual(factors([0.01] * 10), [None] * 10)

    def test_warmup_grenze(self):
        r = [0.01, -0.005] * 20
        out = factors(r)
        self.assertEqual(len(out), len(r))
        # 30 Werte erstmals bei i-1 == 30, also i == 31
        self.assertTrue(all(x is None for x in out[:31]))
        self.assertIsNotNone(out[31])

    def test_kein_lookahead(self):
        r = [0.02, -0.01] * 20
        a = factors(r)
        b = list(r)
        b[-1] = 0.9
        b[-2] = -0.9
        self.assertEqual(a[:-2], factors(b)[:-2])
        # Vorwoche (i-1) und aktuelle Woche (i) fließen nicht in i ein
        c = list(r)
        c[35] = -0.9
        self.assertEqual(factors(c)[35], a[35])
        self.assertEqual(factors(c)[36], a[36])
        self.assertNotEqual(factors(c)[37], a[37])

    def test_alle_null(self):
        self.assertEqual(factors([0.0] * 40)[-1], 0)

    def test_negativer_erwartungswert(self):
        self.assertEqual(factors([-0.01] * 40)[-1], 0)

    def test_nur_gewinne_kappt_bei_eins(self):
        self.assertAlmostEqual(factors([0.01] * 40)[-1], 0.25)

    def test_gegen_brute_force(self):
        r = [0.05, -0.03, 0.02, -0.04, 0.06] * 8
        out = factors(r)
        self.assertAlmostEqual(out[-1], 0.25 * brute(r[:len(r) - 1]), places=4)

    def test_ungueltig(self):
        for bad in (-1, -1.5, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                factors([0.0, bad])


if __name__ == "__main__":
    unittest.main()
