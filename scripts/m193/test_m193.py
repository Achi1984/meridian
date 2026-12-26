from experiment import *
import unittest
class Checks(unittest.TestCase):
    def test_hours(self):
        rows=[dict(entry=0,exit=3600000,notional=500,net=5),
              dict(entry=0,exit=7200000,notional=250,net=-1)]
        self.assertEqual(efficiency(rows),(1000,4))
        self.assertEqual(efficiency([]),(0,None))
    def test_trailing(self):
        b=[dict(open=100,close=100,volume=100) for _ in range(120)]
        b[100]['close']=102
        b[101]['close']=100.9
        self.assertEqual(dynamic(b,100),105)
        b[101]['volume']=99
        self.assertEqual(dynamic(b,100),102)
        self.assertIsNone(dynamic(b,104))
    def test_risk(self):
        b=[dict(time=END-(40-i)*STEP,open=100,close=100,volume=1) for i in range(40)]
        m=(b,{b[0]['time']:.1,b[16]['time']:.01},N-40,{N-40:{'base':True},N-24:{'base':True}})
        summary,t=simulate(dict(A=m,B=m),'base',7,500,250)
        self.assertAlmostEqual(t[0]['notional'],375)
        self.assertAlmostEqual(t[1]['funding'],-3.75)
        self.assertAlmostEqual(t[2]['notional'],(750-7.5-1.05)/2)
        self.assertAlmostEqual(t[2]['funding'],0)
    def test_regime(self):
        a=np.arange(1.,1201)
        p=regime(a,a)
        self.assertTrue(p['bull'][100])
        a[101:]=1.
        self.assertTrue(regime(a,a)['bull'][100])
        self.assertFalse(regime(a,a)['bull'][101])
    def test_lock(self):
        self.assertRaises(ValueError,guard,1798758000000)
    def test_positive_only(self):
        self.assertEqual(trim([10,1,-5],5),11)
    def test_holm(self):
        from sensitivity import holm
        np.testing.assert_allclose(holm([.5,.01,.04]),[.5,.03,.08])
