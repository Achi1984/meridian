import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reference import short, netto, NO_HALF


def bar(o, h=None, l=None, c=None):
    return (o, h if h is not None else o, l if l is not None else o, c if c is not None else o)


class T(unittest.TestCase):
    def test_ende_ohne_beruehrung(self):
        bars = [bar(1)] * 5
        self.assertEqual(short(bars, 0.05), (4, NO_HALF, 1))

    def test_stop_folgeminute(self):
        bars = [bar(1), bar(1, 1.06), bar(1.02), bar(1.03), bar(1.04)]
        self.assertEqual(short(bars, 0.05), (2, NO_HALF, 1.05))

    def test_gap_ueber_schwelle(self):
        bars = [bar(1), bar(1, 1.06), bar(1.2), bar(1.3)]
        t, j, f = short(bars, 0.05)
        self.assertEqual((t, f), (2, 1.2))

    def test_toleranz(self):
        bars = [bar(1), bar(1, 1.05 - 5e-14), bar(1), bar(1)]
        self.assertEqual(short(bars, 0.05)[0], 2)

    def test_beruehrung_im_letzten_bar_zaehlt_nicht(self):
        bars = [bar(1), bar(1), bar(1, 2)]
        self.assertEqual(short(bars, 0.05), (2, NO_HALF, 1))

    def test_halbverkauf_und_trailing(self):
        bars = [bar(1), bar(1, 1, 0.9, 0.94), bar(0.94), bar(0.94, 0.94, 0.8, 0.85),
                bar(0.85, 0.99), bar(0.9), bar(0.9)]
        # j=3, Schwelle ab 3 = min(1, 0.94+0.05)=0.99; Minute 4 High 0.99 -> Schwelle min(.. ,0.8+.05)=.85
        t, j, f = short(bars, 0.05)
        self.assertEqual(j, 3)
        self.assertEqual(t, 5)
        self.assertAlmostEqual(f, 0.9)

    def test_close_zu_spaet_kein_halbverkauf(self):
        bars = [bar(1), bar(1, 1, 1, 0.94), bar(1), bar(1)]
        self.assertEqual(short(bars, 0.05)[1], NO_HALF)

    def test_netto(self):
        self.assertAlmostEqual(netto(1000, 0.95, 0.001, 0.0005), 50 + 1 - 0.5 - 0.475)
        self.assertAlmostEqual(netto(1000, 1.0, 0, 0), 0)


if __name__ == "__main__":
    unittest.main()
