import unittest
from transfer import measure,pd,np

class Transfer(unittest.TestCase):
    def test_timing(self):
        bars=pd.DataFrame(dict(close=np.arange(1.,120),volume=np.ones(119),high=np.arange(2.,121)))
        m=bars.close.copy()**.5
        a=measure(bars,m,101)
        bars.iloc[101:]=1e6
        m.iloc[101:]=100
        self.assertEqual(a,measure(bars,m,101))
        bars.loc[100,'close']=50.
        b=measure(bars,m,101)
        self.assertEqual(a['beta'],b['beta'])
        self.assertNotEqual(a['residual'],b['residual'])

    def test_variance(self):
        bars=pd.DataFrame(dict(close=np.ones(119)))
        with self.assertRaises(ValueError):
            measure(bars,bars.close,101)

    def test_replica(self):
        x=pd.read_csv('transfer.csv').query("symbol=='ALGO'").reset_index(drop=True)
        a=pd.read_csv('../btc171-180/signals.csv')
        pd.testing.assert_frame_equal(x[a.columns],a)

    def test_groups(self):
        d=pd.read_csv('summary.csv').pivot(index=['symbol','year','cost'],columns='filter',values='net')
        self.assertLess((d.up-d.both-d.up_other).abs().max(),1e-6)
