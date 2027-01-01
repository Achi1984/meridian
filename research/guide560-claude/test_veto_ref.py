import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from veto_ref import veto  # noqa: E402

R = 6.0  # Kerzenspanne; Schrittweiten <= 3 halten die True Range exakt bei R


def make(step, rng=R):
    """21 Kerzen: 15 flach bei 100, danach sechs Schritte um `step` abwärts.

    High = Schluss + rng/2, Low = Schluss - rng/2, True Range = rng, ATR20 = rng.
    """
    closes = [100.0] * 15 + [100.0 - step * k for k in range(1, 7)]
    return [[i * 14400, c, c + rng / 2, c - rng / 2, c] for i, c in enumerate(closes)]


class VetoTest(unittest.TestCase):
    def test_grenze_genau_erreicht(self):
        # Differenz 6 * 2 = 12 = 2 * ATR(6)
        self.assertTrue(veto(make(2.0)))

    def test_knapp_darunter(self):
        self.assertFalse(veto(make(1.9)))

    def test_steigend_false(self):
        self.assertFalse(veto(make(-2.0)))

    def test_nur_letzte_20_tr(self):
        bars = make(2.0)
        bars[0][2], bars[0][3] = 1000.0, 0.0  # erste Kerze geht nicht in die ATR ein
        self.assertTrue(veto(bars))

    def test_groessere_letzte_spanne_hebt_schwelle(self):
        bars = make(2.0)
        self.assertTrue(veto(bars))
        bars[-1][3] = bars[-1][4] - 6.0  # TR 9 statt 6, ATR = 6,15, Schwelle 12,3 > 12
        self.assertFalse(veto(bars))

    def test_gap_zaehlt_in_true_range(self):
        bars = make(2.0)
        bars[-1][2] = bars[-1][3] = bars[-1][4]  # Spanne 0, TR nur durch Lücke zum Vorschluss = 2
        # ATR = (19*6 + 2)/20 = 5,8, Schwelle 11,6 <= 12
        self.assertTrue(veto(bars))

    def test_falsche_laenge(self):
        with self.assertRaises(ValueError):
            veto(make(2.0)[1:])


if __name__ == "__main__":
    unittest.main()
