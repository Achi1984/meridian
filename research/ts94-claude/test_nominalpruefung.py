import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))
import nominalpruefung as n

H = 3_600_000
D8 = n.MOMENTUM_START


class T(unittest.TestCase):
    def test_peak_half_open(self):
        lots = [(0, 10, 5.0), (10, 20, 7.0), (5, 15, 1.0)]
        v, a, b = n.peak(lots)
        self.assertEqual((v, a, b), (8.0, 10, 15))  # [0,10) endet vor 10

    def test_parse(self):
        t = "arm,start,lot,end,request,joint,shared\nX,1,l,2,3,4,5.5\n"
        self.assertEqual(n.parse(t), [(1, 2, 5.5)])

    def test_scenario_constants(self):
        self.assertAlmostEqual(n.MOMENTUM_B, 90.9090909, 5)
        self.assertEqual(n.SPLIT - n.MOMENTUM_START, 21 * 24 * H)

    def test_hours_split(self):
        # shared=0 bis Datenende; Lot deckt Split ab: 2h vor, 3h nach
        lots = [(n.SPLIT - 2 * H, n.SPLIT + 3 * H, 1000.0)]
        segs, end = n.segments(lots)
        self.assertEqual(end, n.SPLIT + 3 * H)
        # A: 1000+1000 -> 5,5 % -> 110 > 10 ueber das ganze Fenster
        pre, post = n.hours_over(segs, lambda s: s + 1000, 0.05)
        self.assertAlmostEqual(post, 3.0)
        self.assertAlmostEqual(pre, (n.SPLIT - D8) / H)
        # B: nur Lot-Zeit zaehlt: 500+90.9=590 * 0.055 > 10; ohne Lot 5 -> nein
        pre, post = n.hours_over(segs, lambda s: s / 2 + n.MOMENTUM_B, 0.05)
        self.assertAlmostEqual(pre, 2.0)
        self.assertAlmostEqual(post, 3.0)

    def test_threshold_strict(self):
        segs = [(D8, D8 + H, 10 / 0.055)]
        self.assertEqual(n.hours_over(segs, lambda s: s, 0.05)[0], 0.0)

    def test_analyse_runs(self):
        lots = [(D8 + H, D8 + 3 * H, 50.0), (D8 + 2 * H, D8 + 4 * H, 30.0)]
        r = n.analyse(lots)
        self.assertEqual(r["spitze_shared"], 80.0)
        self.assertEqual(r["datenende"], D8 + 4 * H)


if __name__ == "__main__":
    unittest.main()

class CommonWindow(unittest.TestCase):
    def test_paired_hours(self):
        import csv
        from pathlib import Path
        root=Path(__file__).resolve().parent.parent/'ts94'
        lots=n.parse((root/'lots.csv').read_text())
        start=min(v[0] for v in lots)
        self.assertEqual((start-D8)/H,115)
        segments=[v for v in n.segments(lots)[0] if v[0]>=start]
        rows=list(csv.DictReader((root/'results.csv').read_text().splitlines()))
        for row in rows:
            f=(lambda v:v/2+n.MOMENTUM_B) if row['mode']=='shared' else (lambda v:v+1000)
            for shock,key in [(0.05,'above_055_h'),(0.10,'above_105_h')]:
                self.assertAlmostEqual(n.hours_over(segments,f,shock)[int(row['window']=='partial')],float(row[key]))
