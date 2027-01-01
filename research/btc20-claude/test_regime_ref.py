import unittest

from regime_ref import net, states


class StatesTest(unittest.TestCase):
    def test_laenge_und_anfang(self):
        self.assertEqual(states([]), [])
        self.assertEqual(states([1.0] * 20), [0] * 20)

    def test_ausbruch_hoch_und_tief(self):
        base = [100.0 + (i % 2) for i in range(20)]
        self.assertEqual(states(base + [102.0])[-1], 1)
        self.assertEqual(states(base + [99.0])[-1], -1)

    def test_strikt_gleichstand_schreibt_fort(self):
        base = [100.0 + (i % 2) for i in range(20)]
        self.assertEqual(states(base + [101.0]), [0] * 21)
        self.assertEqual(states(base + [102.0, 101.0, 100.0])[-3:], [1, 1, 1])
        self.assertEqual(states(base + [99.0, 100.0]), [0] * 20 + [-1, -1])

    def test_fenster_ohne_aktuellen_wert(self):
        opens = [10.0] * 20 + [11.0, 11.0]
        self.assertEqual(states(opens)[-2:], [1, 1])

    def test_umschlag(self):
        base = [100.0 + (i % 2) for i in range(20)]
        self.assertEqual(states(base + [105.0, 90.0])[-2:], [1, -1])


class NetTest(unittest.TestCase):
    def test_ohne_kosten(self):
        self.assertAlmostEqual(net(100, 110, 0, 0), 0.10)

    def test_kosten_auf_jeweiliges_nominal(self):
        self.assertAlmostEqual(net(100, 110, 0, 10), 0.10 - 0.001 * 2.1)

    def test_funding_vorzeichen(self):
        self.assertAlmostEqual(net(100, 100, 1, 0), -0.01)
        self.assertAlmostEqual(net(100, 100, -1, 0), 0.01)

    def test_verlust(self):
        self.assertAlmostEqual(net(200, 100, 0, 0), -0.5)

    def test_ungueltige_preise(self):
        with self.assertRaises(ValueError):
            net(0, 1, 0, 0)


if __name__ == "__main__":
    unittest.main()
