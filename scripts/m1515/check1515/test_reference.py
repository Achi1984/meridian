import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reference import signals  # noqa: E402


class SignalsTest(unittest.TestCase):
    def test_alle_wahr(self):
        self.assertEqual(signals(100, 120, 90, 80, 0.6, 0.4), (True, True, True))

    def test_alle_falsch(self):
        self.assertEqual(signals(100, 110, 90, 100, 0.4, 0.4), (False, False, False))

    def test_grenze_o7(self):
        self.assertEqual(signals(100, 120, 90, 80, 0.6, 0.4)[2], True)
        self.assertEqual(signals(100, 119.99, 90, 80, 0.6, 0.4)[2], False)

    def test_gleichheit_ist_nicht_kleiner(self):
        self.assertFalse(signals(100, 130, 90, 100, 0.6, 0.4)[0])
        self.assertFalse(signals(100, 130, 90, 90, 0.6, 0.4)[2])
        self.assertFalse(signals(100, 130, 90, 80, 0.5, 0.5)[1])

    def test_dritter_braucht_alle_bedingungen(self):
        self.assertFalse(signals(100, 130, 90, 80, 0.4, 0.6)[2])
        self.assertFalse(signals(100, 130, 70, 80, 0.6, 0.4)[2])

    def test_fehlender_anteil(self):
        self.assertEqual(signals(100, 130, 90, 80, None, 0.4), (True, None, None))
        self.assertEqual(signals(100, 130, 90, 80, 0.6, None), (True, None, None))
        self.assertEqual(signals(100, 130, 90, 120, None, None), (False, None, None))

    def test_anteilsgrenzen(self):
        self.assertEqual(signals(100, 130, 90, 80, 1, 0), (True, True, True))
        self.assertEqual(signals(100, 130, 90, 80, 0, 0)[1], False)

    def test_ungueltige_preise(self):
        for bad in (0, -1, float("nan"), float("inf"), None, True, "1"):
            with self.assertRaises(ValueError):
                signals(bad, 1, 1, 1, 0.5, 0.5)
            with self.assertRaises(ValueError):
                signals(1, 1, 1, bad, 0.5, 0.5)

    def test_ungueltige_anteile(self):
        for bad in (-0.01, 1.01, float("nan"), True, "0.5"):
            with self.assertRaises(ValueError):
                signals(1, 1, 1, 1, bad, 0.5)
            with self.assertRaises(ValueError):
                signals(1, 1, 1, 1, 0.5, bad)


if __name__ == "__main__":
    unittest.main()
