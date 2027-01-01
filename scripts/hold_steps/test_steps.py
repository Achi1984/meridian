import unittest
from steps import account, passive, policy


class Tests(unittest.TestCase):
    def test_pairs_delay_and_reentry(self):
        bars = [(i,p,p) for i,p in enumerate([100]*200+[80]*6+[120]*8)]
        self.assertEqual(policy(bars)[200:],[1,1,1,.75,.75,.5,.5,.25,.25,.5,.5,.75,.75,1])
        self.assertEqual(policy(bars[:207]),policy(bars)[:207])

    def test_interruption(self):
        b = [(i,p,p) for i,p in enumerate([100]*200+[90,100,90,110,90,100,90])]
        self.assertEqual(min(policy(b)),1)

    def test_costs(self):
        r = account([(i,100,100) for i in range(6)],[1,.75,.5,.25,.5,1],.005)
        self.assertAlmostEqual(r['net'],-r['cost'])
        self.assertEqual(r['changes'],5)

    def test_fixed_units(self):
        r = account([(1,100,100),(2,200,200)],[.5,.5],0)
        self.assertAlmostEqual(r['net'],500)
        self.assertEqual(r['changes'],0)

    def test_overnight(self):
        r = account([(1,100,100),(2,60,60)],[1,.75],0)
        self.assertAlmostEqual(r['dd'],40)

    def test_matches(self):
        bars = [(1,100,120),(2,50,80),(3,130,130)]
        for mode,key in [('usd','avg_usd'),('weight','avg_pct')]:
            r = passive(bars,.005,70,mode)
            self.assertAlmostEqual(r[key],70)
            self.assertEqual(r['changes'],0)
        self.assertIsNone(passive(bars,.005,2000,'usd'))
