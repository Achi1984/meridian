from transfer import *
import unittest
class Cross(unittest.TestCase):
    def test_strict(self):
        self.assertTrue(majority((2,1,1),(2,1.1,1)))
        self.assertFalse(majority((2,1,1),(2,1,1)))
        self.assertFalse(majority((0,0,0),(2,2,1)))
        self.assertFalse(majority((2,0,1),(0,0,0)))
        self.assertFalse(majority((2,1.1,1),(2,2,1)))
    def test_clock(self):
        panel=[(1,1,10000.)]*100
        spot=[(1,0,10000.)]*100
        first=choose([96],spot,panel)
        self.assertEqual(first['pressure'],[96])
        self.assertEqual(first['liquid_pressure'],[])
        panel[96]=(0,0,1e9)
        self.assertEqual(first,choose([96],spot,panel))
        panel[95]=(1,1,50000)
        spot[95]=(1,0,50000)
        self.assertEqual(choose([96],spot,panel)['liquid_pressure'],[96])
    def test_cutoff(self):
        self.assertRaises(ValueError,guard,1798758000000)
    def test_parse(self):
        for unit in (1,1000):
            x=[START*unit,0,0,0,0,2,(START+STEP)*unit-1,10,1,1]
            self.assertEqual(parse(x,unit),(START,(2,1,10)))
            x[-1]=3
            self.assertRaises(ValueError,parse,x,unit)
    def test_allocation(self):
        b=[dict(open=100.,time=START+i*STEP) for i in range(160)]
        b[120]['open']=110.
        x=simulate('TEST',b,{},'base',[100,104],7)
        y=simulate('TEST',b,{},'pressure',[104],7)
        self.assertEqual(x['trades'],1)
        self.assertEqual(y['trades'],1)
        self.assertAlmostEqual(x['net'],-1.4)
        self.assertAlmostEqual(y['net'],98.53)
        self.assertEqual(y['no5w'],0)
        self.assertEqual(y['no3'],0)
