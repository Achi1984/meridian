import unittest

from episode_ref import episode


class EpisodeTest(unittest.TestCase):
    def test_kein_rueckgang(self):
        self.assertEqual(episode([1, 2, 3]), (0, 0, 0, 0))
        self.assertEqual(episode([5]), (0, 0, 0, 0))
        self.assertEqual(episode([2, 2, 2]), (0, 0, 0, 0))

    def test_mit_erholung(self):
        self.assertEqual(episode([100, 50, 100]), (0.5, 0, 1, 2))

    def test_ohne_erholung(self):
        self.assertEqual(episode([100, 80, 90]), (0.2, 0, 1, None))

    def test_gleichstand_fruehestes_tief(self):
        self.assertEqual(episode([100, 50, 60, 50]), (0.5, 0, 1, None))

    def test_gleichstand_zwei_episoden(self):
        self.assertEqual(episode([100, 50, 100, 200, 100]), (0.5, 0, 1, 2))

    def test_letzter_stand_auf_hoch(self):
        self.assertEqual(episode([100, 100, 50, 100]), (0.5, 1, 2, 3))

    def test_erholung_ueber_hoch(self):
        self.assertEqual(episode([100, 60, 99, 120]), (0.4, 0, 1, 3))

    def test_groesserer_spaeterer_rueckgang(self):
        self.assertEqual(episode([100, 90, 200, 100, 150]), (0.5, 2, 3, None))

    def test_ungueltig(self):
        for bad in ([], [0, 1], [-1], [float("nan")], [float("inf")], [True]):
            with self.assertRaises(ValueError):
                episode(bad)


if __name__ == "__main__":
    unittest.main()
