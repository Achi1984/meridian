import math
import random
import unittest

from phase import phasen, WARMUP


def serie(n, seed=1):
    r = random.Random(seed)
    p, out = 100.0, []
    for _ in range(n):
        p *= 1 + r.gauss(0.0005, 0.01)
        out.append(p)
    return out


class PhaseTest(unittest.TestCase):
    def test_warmup_unbekannt(self):
        p = phasen(serie(100))
        self.assertTrue(all(x is None for x in p[:64]))
        self.assertIsNotNone(p[64])
        self.assertEqual(phasen(serie(64)), [None] * 64)
        self.assertEqual(phasen([]), [])

    def test_trend_grenzen(self):
        c = [100.0] * 80
        self.assertEqual(phasen(c)[64][0], "ab")  # Rendite 0 -> <= 0
        c = [100.0] * 80
        c[63] = 100.01  # t=64: c[63]/c[0]
        self.assertEqual(phasen(c)[64][0], "auf")
        c[63] = 99.99
        self.assertEqual(phasen(c)[64][0], "ab")

    def test_vol_gleich_median_ist_niedrig(self):
        self.assertEqual(phasen([100.0] * 80)[64][1], "niedrig")

    def test_vol_hoch_und_niedrig(self):
        c = [100.0 * 1.0001 ** i for i in range(64)]
        # ruhig bis 63, dann starke Schwankung
        for i in range(64, 90):
            c.append(c[-1] * (1.05 if i % 2 else 0.95))
        p = phasen(c)
        self.assertEqual(p[85][1], "hoch")
        ruhig = [100.0 + (i % 2) * 2 for i in range(64)]
        for i in range(64, 90):
            ruhig.append(ruhig[-1] * 1.0001)
        self.assertEqual(phasen(ruhig)[85][1], "niedrig")

    def test_zukunft_aendert_nichts(self):
        c = serie(200)
        basis = phasen(c)
        for t in (64, 90, 150, 199):
            d = list(c)
            for j in range(t, len(d)):
                d[j] *= 3.7 + j  # Kurs t und später verändern
            neu = phasen(d)
            self.assertEqual(neu[: t + 1], basis[: t + 1], t)
        # Kürzen ändert nichts am Präfix
        self.assertEqual(phasen(c[:120]), basis[:120])

    def test_kurs_bei_t_minus_1_zaehlt(self):
        c = serie(120)
        hoch, tief = list(c), list(c)
        hoch[99] = c[36] * 2  # Trend für t=100: c[99]/c[36]
        tief[99] = c[36] * 0.5
        self.assertEqual(phasen(hoch)[100][0], "auf")
        self.assertEqual(phasen(tief)[100][0], "ab")
        self.assertEqual(phasen(hoch)[99], phasen(tief)[99])

    def test_aktuelle_vol_nicht_im_median(self):
        # Manuelle Kontrolle für t=64 ohne Hilfsfunktionen
        import statistics
        c = serie(70, seed=5)
        r = [c[i] / c[i - 1] - 1 for i in range(1, 70)]  # r[k] = Rendite Tag k+1
        def v(s):
            return statistics.stdev(r[s - 20 : s])  # Renditen Tage s-19..s
        erwartet_med = statistics.median([v(s) for s in range(20, 63)])  # s <= t-2 = 62
        erwartet = "hoch" if v(63) > erwartet_med else "niedrig"
        self.assertEqual(phasen(c)[64][1], erwartet)

    def test_ungueltige_kurse(self):
        for schlecht in (0, -1, float("nan"), float("inf"), None, True):
            with self.assertRaises(ValueError):
                phasen([100.0, schlecht, 101.0])


if __name__ == "__main__":
    unittest.main()
