import unittest
from frozen280 import residual,pd,np

class Frozen(unittest.TestCase):
    def test_beta(self):
        x=np.arange(1.,102.)
        self.assertAlmostEqual(residual(x,x),0.)
        y=x.copy()
        y[-1]*=.95
        self.assertLess(residual(y,x),0)
        y[-1]=102.
        self.assertGreater(residual(y,x),0)
    def test_flat(self):
        with self.assertRaises(ValueError):
            residual(np.ones(101),np.ones(101))
    def test_selection(self):
        a=pd.read_csv('signals.csv',parse_dates=['start'])
        self.assertTrue(((a.side*a.residual<0)==a.selected).all())
        self.assertTrue((a.start.dt.minute%15==1).all())
        self.assertTrue((a.groupby(['side','symbol']).start.diff().dropna()>=pd.Timedelta('120min')).all())
