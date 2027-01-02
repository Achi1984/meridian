import unittest
from portfolio import panel
from audit import np,pd,compare,kelly,allocate,trade

class Tests(unittest.TestCase):
    def test_loss(self):
        np.testing.assert_allclose(kelly(np.full((26,4),-.02)),0)

    def test_interior(self):
        # 13 wins of 50%, 13 losses of 1/3. Full optimum 50%.
        self.assertAlmostEqual(kelly(np.array([[.5],[-1/3]]*13))[0],.125,places=6)

    def test_joint(self):
        a=np.array([[.3,-.2],[-.2,.3]]*13)
        np.testing.assert_allclose(kelly(a),[.125,.125],atol=1e-6)

    def test_fee(self):
        w=np.array([0.,1.])
        p,_=trade(np.array([100.,0.]),100,w,.0021)
        self.assertAlmostEqual(p[1],100*.9979/1.0021)
        self.assertEqual(allocate(np.zeros((1,2)),[w],.0021)['end'],round(10*p[1],2))

    def test_no_future(self):
        f=pd.DataFrame({'a':[.01]*27},index=pd.date_range('2024-01-07',periods=27,freq='W-SUN'))
        f.iloc[-1,0]=-.9
        self.assertAlmostEqual(compare(f,0)['kelly']['end'],775.)

    def test_gaps(self):
        f,flags=panel(7)
        self.assertEqual(len(f),141)
        self.assertEqual(sum(sum(g.iloc[26:]) for _,g in flags.groupby(flags.index.year)),32)
        with self.assertRaises(ValueError):
            compare(f,0)
        with self.assertRaises(ValueError):
            kelly(np.zeros((25,2)))
