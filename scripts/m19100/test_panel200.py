import unittest
from history import LOCK
from panel200 import DAY, STEP, snapshots, outcomes, build


class PanelTests(unittest.TestCase):
    def test_exact_closes(self):
        t=1704067200000
        bars={t-k*STEP:(0,0,0,k) for k in (33,17,1)}
        self.assertEqual(snapshots(t,bars),(33,17,1))
        bars[t]=(0,0,0,1234)
        self.assertEqual(snapshots(t,bars),(33,17,1))

    def test_actual_settlements_including_two_hour_grid(self):
        t=1704067200000
        prices={t:90,t+STEP:100,t+8*STEP:150,t+DAY:95,t+DAY+STEP:80}
        rates={t:.5,t+8*STEP:.01,t+DAY:-.001,t+DAY+2*STEP:.5}
        l7,l14,s7,s14=outcomes(t,prices,rates)
        self.assertAlmostEqual(l7,(-20-1.5+.095-180*.0007)/100)
        self.assertAlmostEqual(l14,(-20-1.5+.095-180*.0014)/100)
        self.assertAlmostEqual(s7,(20+1.5-.095-180*.0007)/100)
        self.assertAlmostEqual(s14,(20+1.5-.095-180*.0014)/100)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            snapshots(1704067200001,{})
        with self.assertRaises(ValueError):
            build('/tmp','other')
        with self.assertRaises(ValueError):
            outcomes(LOCK//DAY*DAY,{},{})
        with self.assertRaises(ValueError):
            snapshots(LOCK,{})
