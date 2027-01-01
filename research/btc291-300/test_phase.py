import unittest
from phase300 import state,pd
class Test(unittest.TestCase):
    def setUp(self):
        self.x=pd.Series(range(1,202),index=pd.date_range('2021-01-01',periods=201))
    def test_strict(self):
        t=self.x.index[-1]
        self.x.iloc[-1]=1
        self.assertEqual(state(self.x,t,1)[0],self.x.index[-2])
        self.assertTrue(state(self.x,t,1)[3])
        self.assertFalse(state(self.x,t,-1)[3])
        self.assertTrue(state(self.x,t+pd.Timedelta('1min'),-1)[3])
    def test_history(self):
        with self.assertRaises(ValueError):
            state(self.x,self.x.index[-2],1)
    def test_stale(self):
        with self.assertRaises(ValueError):
            state(self.x,self.x.index[-1]+pd.Timedelta('2D'),1)
