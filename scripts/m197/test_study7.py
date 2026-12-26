import unittest
from study7 import decisions,random_check,timing,np,guard
class Check(unittest.TestCase):
    def setUp(self):
        self.b=[dict(open=100,close=100,volume=1) for i in range(481)]
    def test_slope(self):
        self.b[239]['close']=101
        for earlier,expected in [(99,480),(101,240),(102,240)]:
            self.b[209]['close']=earlier
            self.assertEqual(decisions(self.b)['combo'],expected)
    def test_entry(self):
        self.b[239]['close']=101
        self.b[5]['open']=102
        self.assertEqual(decisions(self.b),dict(extend=480,combo=240,trail=240))
    def test_trailing(self):
        self.b[239]['close']=101
        self.b[240]['close']=98
        self.assertEqual(decisions(self.b)['trail'],241)
        self.b[242]['volume']=0
        self.assertEqual(timing(self.b,'trail',241,1),(5,243,243,1.))
    def test_random(self):
        years=np.array([2022,2022,2026,2026,2026])
        vals=np.array([1.,1.,-5.,-5.,-5.])
        mask=np.array([True,False,True,True,False])
        result=random_check(years,vals,mask,np.random.default_rng(16).random((10000,5)))
        self.assertEqual(result['random_mean'],-9)
        self.assertEqual(result['p'],1)
    def test_lock(self):
        with self.assertRaises(ValueError):guard(1798758000000)
