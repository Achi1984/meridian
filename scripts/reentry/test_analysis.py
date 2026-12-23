import unittest
from diagnose import phase,summary
from recovery import restore


class Test(unittest.TestCase):
    def setUp(self):
        self.bars = [(i,p,p) for i,p in enumerate([100]*205+[75,84,86,88,89,90,90])]

    def test_phase(self):
        self.assertEqual(phase(self.bars,205),'flat')
        self.assertEqual(phase(self.bars,206),'bear')
        self.assertEqual(phase(self.bars,207),'recovery')
        self.assertEqual(phase(self.bars[:205]+[(205,120,120)],206),'bull')

    def test_delay_and_rejoin(self):
        original = [1]*205+[.25]*6+[.5]
        goals = restore(self.bars,original)
        self.assertEqual(goals[205:],[.25,.25,.25,.25,.5,.5,.5])
        self.assertEqual(restore(self.bars[:209],original[:209]),goals[:209])

    def test_no_change_above_floor(self):
        self.assertEqual(restore(self.bars,[.75]*212),[.75]*212)

    def test_roundtrip(self):
        goals = [1]*204+[.5]*2+[1]*6
        rows,s = summary(self.bars,202,212,goals,.0025)
        self.assertEqual(s['count'],1)
        self.assertGreater(s['positive'],0)
        self.assertEqual(len(rows),2)
        self.assertAlmostEqual(s['delta'],sum(s[p] for p in ['flat','recovery','bull','bear']))

    def test_final_cash(self):
        rows,s = summary(self.bars,202,212,[1]*204+[.25]*8,.005)
        self.assertAlmostEqual(s['delta'],s['positive']+s['negative'])
        self.assertEqual(rows[-1]['end_price'],'close')
