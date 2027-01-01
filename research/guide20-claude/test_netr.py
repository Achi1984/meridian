import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import netr


class NetR(unittest.TestCase):
    def test_long_basis(self):
        # (110-100 - 0.0008*210)/(10+0.16)
        self.assertAlmostEqual(netr.net_r("long", 100, 110, 90), (10 - 0.168) / 10.16)

    def test_short_basis(self):
        self.assertAlmostEqual(netr.net_r(-1, 100, 90, 110), (10 - 0.0008 * 190) / 10.16)

    def test_gap_long_unter_stop(self):
        # Gap: Ausstieg 80 statt Stop 90 -> schlechter als -1R
        r = netr.net_r(1, 100, 80, 90)
        self.assertAlmostEqual(r, (-20 - 0.0008 * 180) / 10.16)
        self.assertLess(r, -1.5)

    def test_gap_short_ueber_stop(self):
        r = netr.net_r(-1, 100, 125, 110)
        self.assertAlmostEqual(r, (-25 - 0.0008 * 225) / 10.16)
        self.assertLess(r, -1.5)

    def test_negative_fundingkosten(self):
        ohne = netr.net_r(1, 100, 110, 90, funding=0.0)
        mit = netr.net_r(1, 100, 110, 90, funding=-0.5)
        self.assertAlmostEqual(ohne - mit, 0.5 / 10.16)
        self.assertAlmostEqual(mit, (10 - 0.5 - 0.168) / 10.16)

    def test_positives_funding_erhoeht(self):
        self.assertGreater(netr.net_r(-1, 100, 100, 110, funding=0.3),
                           netr.net_r(-1, 100, 100, 110, funding=0.0))

    def test_kostenstress(self):
        res = netr.cost_stress(1, 100, 110, 90, funding=-0.2)
        d = 10.16
        self.assertAlmostEqual(res["0.0008"], (10 - 0.2 - 0.0008 * 210) / d)
        self.assertAlmostEqual(res["0.0016"], (10 - 0.2 - 0.0016 * 210) / d)
        self.assertAlmostEqual(res["0.0008+slip"], (10 - 0.2 - 0.0022 * 210) / d)
        self.assertAlmostEqual(res["0.0016+slip"], (10 - 0.2 - 0.0030 * 210) / d)
        v = list(res.values())
        self.assertEqual(sorted(v, reverse=True)[0], res["0.0008"])

    def test_nenner_unabhaengig_vom_cost(self):
        a = netr.net_r(1, 100, 100, 90, cost=0.0)
        b = netr.net_r(1, 100, 100, 90, cost=0.0016)
        self.assertAlmostEqual(a, 0.0)
        self.assertAlmostEqual(b, -0.0016 * 200 / 10.16)

    def test_ungueltig(self):
        with self.assertRaises(ValueError):
            netr.net_r(1, 100, 110, 105)
        with self.assertRaises(ValueError):
            netr.net_r(0, 100, 110, 90)


if __name__ == "__main__":
    unittest.main()
