import unittest
from study import *
def market0(n=150):
    return Market([dict(time=i*STEP,open=100.,close=100.,high=100.,low=100.) for i in range(n)],{},[1.]*n)
class Checks(unittest.TestCase):
    def test_tie(self):
        m=market0()
        a,ts=account({'A':m,'B':m},{'B':[100],'A':[100]},7)
        self.assertEqual([x['qty'] for x in ts],[5,5])
        self.assertAlmostEqual(a['net'],-1.4)
    def test_cap(self):
        m=market0()
        res,ts=account({'A':m,'B':m},{'B':[101],'A':[100]},7,500.)
        self.assertEqual(ts[0]['qty'],5.)
        self.assertAlmostEqual(ts[1]['qty'],4.9965)
    def test_boundaries(self):
        m=market0()
        m.r={100*STEP:.9,116*STEP:.01}
        a,t=account({'A':m},{'A':[100,108,116,134]},7)
        self.assertEqual([x['funding'] for x in t],[-10,0])
        self.assertEqual(a['pending'],1)
        self.assertAlmostEqual(t[1]['qty'],9.886)
    def test_trail(self):
        b=market0().b
        b[102]['close']=102.
        b[103]['close']=101.
        b[104]['close']=100.
        self.assertEqual(exit_at(b,100,True),105)
        self.assertEqual(exit_at(b,100,False),116)
        self.assertIsNone(exit_at(b,134,True))
    def test_no_future(self):
        m=market0(900)
        m.r={0:-.01,800*STEP:.01}
        before=indicators(m,[800])
        self.assertFalse(before[800]['funding_pos'])
        m.b[800]['close']=400
        m.v[800]=300
        self.assertEqual(before,indicators(m,[800]))
        self.assertIsNone(indicators(m,[100])[100]['highvol'])
    def test_no_loss_removal(self):
        self.assertEqual(remove([1,2,-1],5),3)
    def test_vienna(self):
        self.assertRaises(ValueError,guard,1798758000000)
