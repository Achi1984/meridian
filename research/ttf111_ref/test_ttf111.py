import unittest

from ttf111 import ERLEDIGT, HALB, VOLL, Wiedereinstieg


class WiedereinstiegTest(unittest.TestCase):
    def setUp(self):
        self.a = Wiedereinstieg()

    def test_einzelne_warnung_loest_nichts_aus(self):
        self.assertIsNone(self.a.schritt(True, False))
        self.assertIsNone(self.a.schritt(False, True))
        self.assertEqual(self.a.zustand, VOLL)
        self.assertEqual(self.a.exposure, 1.0)

    def test_beide_warnungen_halbieren_einmal(self):
        self.assertEqual(self.a.schritt(True, True), "HALBIEREN")
        self.assertEqual(self.a.exposure, 0.5)
        self.assertIsNone(self.a.schritt(True, True))
        self.assertEqual(self.a.exposure, 0.5)

    def test_aufbau_erst_wenn_beide_aus(self):
        self.a.schritt(True, True)
        self.assertIsNone(self.a.schritt(True, False))
        self.assertIsNone(self.a.schritt(False, True))
        self.assertEqual(self.a.zustand, HALB)
        self.assertEqual(self.a.schritt(False, False), "AUFBAUEN")
        self.assertEqual(self.a.zustand, ERLEDIGT)
        self.assertEqual(self.a.exposure, 1.0)

    def test_kein_neues_signal_bis_reset(self):
        self.a.woche([(1, 1), (0, 0)])
        for b, d in [(1, 1), (0, 0), (1, 1), (1, 0)]:
            self.assertIsNone(self.a.schritt(b, d))
        self.assertEqual(self.a.zustand, ERLEDIGT)

    def test_reset_erlaubt_neue_woche(self):
        self.a.woche([(1, 1), (0, 0)])
        self.a.reset()
        self.assertEqual(self.a.zustand, VOLL)
        self.assertEqual(self.a.schritt(1, 1), "HALBIEREN")

    def test_woche_signalfolge(self):
        folge = [(0, 0), (1, 0), (1, 1), (1, 1), (0, 1), (0, 0), (1, 1)]
        self.assertEqual(
            self.a.woche(folge),
            [None, None, "HALBIEREN", None, None, "AUFBAUEN", None],
        )

    def test_woche_ohne_aufbau_bleibt_halb(self):
        self.a.woche([(1, 1), (1, 0), (0, 1)])
        self.assertEqual(self.a.zustand, HALB)
        self.assertEqual(self.a.exposure, 0.5)


if __name__ == "__main__":
    unittest.main()
