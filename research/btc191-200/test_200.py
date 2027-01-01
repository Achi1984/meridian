import unittest
from cascade import peak,window,pd
from pre import prior

class Audit(unittest.TestCase):
    def test_peak(self):
        self.assertEqual(peak([60,0,59,59]),2)
        self.assertEqual(peak([12,40,70]),3)
        self.assertEqual(peak([]),0)

    def test_received(self):
        end=900000000
        self.assertEqual(window([(0,2,'buy'),(1,end,'buy'),(2,2,'sell'),(end,2,'buy')],end),[0])

    def test_prior(self):
        a=pd.Series([1.,2.,9.],index=[1,2,3])
        self.assertEqual(prior(a,3),(2,1))
        self.assertTrue(pd.isna(prior(a,2)[0]))

    def test_replica(self):
        d=pd.read_csv('events.csv')
        orig=pd.read_csv('../btc181-190/up26.csv')
        x=d[d.symbol.isin(['ADA','ALGO','XLM'])&d.start.str.startswith('2026')]
        pd.testing.assert_frame_equal(x[orig.columns].reset_index(drop=True),orig)
        self.assertEqual(len(d),924)

    def test_signal_clock(self):
        d=pd.read_csv('panel.csv')
        self.assertTrue(d.hour.notna().all())
        self.assertFalse(d.duplicated(['symbol','cost','start']).any())
