import unittest
from datetime import date, timedelta

import reference as r


class ShortTest(unittest.TestCase):
    def test_gewinn_ohne_kosten(self):
        self.assertAlmostEqual(r.short(1000, 0.9, 0, 0), 100)

    def test_verlust_und_funding(self):
        self.assertAlmostEqual(r.short(1000, 1.1, 0.01, 0), -100 + 10)
        self.assertAlmostEqual(r.short(1000, 1.0, -0.02, 0), -20)

    def test_kosten_beide_seiten(self):
        self.assertAlmostEqual(r.short(1000, 0.5, 0, 0.001), 500 - 1 - 0.5)

    def test_teilgewicht_linear(self):
        a = r.short(1000, 0.8, 0.003, 0.0005)
        self.assertAlmostEqual(r.short(250, 0.8, 0.003, 0.0005) * 4, a)


class StressTest(unittest.TestCase):
    def mondays(self, n):
        d = date(2024, 1, 1)
        return [(d + timedelta(weeks=i)).isoformat() for i in range(n)]

    def test_basis(self):
        w = self.mondays(12)
        p = [float(i + 1) for i in range(12)]
        t, nw, nt, nu = r.stress(p, w)
        self.assertEqual(t, 78)
        self.assertEqual(nw, 78 - (12 + 11 + 10 + 9 + 8))
        self.assertEqual(nt, 78 - sum(range(3, 13)))
        self.assertEqual(nu, 78 - sum(range(3, 13)))  # Wochen ⊂ Trades

    def test_gleichstand_frueher(self):
        w = self.mondays(7)
        p = [1.0] * 7
        _, nw, _, _ = r.stress(p, w)
        self.assertEqual(nw, 2.0)
        w2 = ["2024-01-01"] * 12
        _, _, nt, _ = r.stress([1.0] * 12, w2)
        self.assertEqual(nt, 2.0)

    def test_woche_mit_mehreren_trades_und_netto(self):
        w = ["2024-01-01", "2024-01-01", "2024-01-08"]
        t, nw, nt, nu = r.stress([5.0, -3.0, 1.0], w)
        self.assertEqual((t, nw, nt, nu), (3.0, 0.0, -3.0, 0.0))
        # Woche 1 netto 2 >0, Woche 2 netto 1 >0: beide entfernt
        w = ["2024-01-01", "2024-01-01", "2024-01-08"]
        self.assertEqual(r.stress([1.0, -3.0, 4.0], w)[1], -2.0)  # negative Woche bleibt

    def test_negative_wochen_bleiben(self):
        w = self.mondays(2)
        self.assertEqual(r.stress([-5.0, -1.0], w), (-6.0, -6.0, -6.0, -6.0))

    def test_eingabe(self):
        with self.assertRaises(ValueError):
            r.stress([1.0], ["2024-01-02"])
        with self.assertRaises(ValueError):
            r.stress([1.0, 2.0], ["2024-01-01"])


class HolmTest(unittest.TestCase):
    def test_bekannt(self):
        self.assertEqual(r.holm([0.01, 0.04, 0.03]), [0.03, 0.06, 0.06])

    def test_336(self):
        p = [(i + 1) / 10000 for i in range(336)]
        q = r.holm(list(reversed(p)))
        self.assertEqual(len(q), 336)
        self.assertAlmostEqual(min(q), 336 * 0.0001)
        self.assertTrue(all(a <= 1 for a in q))
        s = sorted(q)
        self.assertEqual(s, sorted(s))
        for a, b in zip(r.holm(p), p):
            self.assertGreaterEqual(a, b)

    def test_eins_und_deckel(self):
        self.assertEqual(r.holm([1.0, 0.9]), [1.0, 1.0])
        with self.assertRaises(ValueError):
            r.holm([1.1])


if __name__ == "__main__":
    unittest.main()
