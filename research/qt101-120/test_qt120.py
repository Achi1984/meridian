from datetime import timedelta
from io import StringIO
import unittest
from audit120 import *
from forward100 import START,WEEK,HEADER,PIN,evaluate


class Tests(unittest.TestCase):
    def test_strata(self):
        x=strata()
        self.assertEqual((x.off+x.on).sum(),1064)
        self.assertTrue(x.contrast_bp.isna().equals((x.off*x.on)==0))

    def test_losses(self):
        d=downside(history()['residual'])
        self.assertAlmostEqual(d.end_usd.iloc[0],1637.8007503511756)
        self.assertAlmostEqual(d.worst_pct.iloc[0]/4,d.worst_pct.iloc[1])
        self.assertTrue(d.share_pct.between(0,100).all())

    def test_no_future(self):
        x=np.random.default_rng(42).normal(.001,.05,(18,2))
        d=pd.DataFrame(x,columns=['RE134','residual'],index=pd.date_range('2024-01-02',freq='7D',periods=18))
        baseline=portfolio_path(d,.001)[1]
        d.iloc[12:]*=-1
        after=portfolio_path(d,.001)[1]
        for j in range(4):
            self.assertEqual(baseline[j]['re134'],after[j]['re134'])
            self.assertEqual(baseline[j]['residual'],after[j]['residual'])
        with self.assertRaises(ValueError):
            portfolio_path(d.drop(d.index[2]),.001)

    def test_weights(self):
        x=np.array([[-.1,-.2],[.1,.2]]*6)
        w=targets(x)
        np.testing.assert_allclose(w[1],[2/3,1/3])
        self.assertTrue((w>=0).all())
        self.assertTrue((w.sum(axis=1)<=1).all())
        with self.assertRaises(ValueError):
            targets(x[:-1])

    def test_costs(self):
        x,log=run(history()['residual'])
        self.assertEqual((len(x),len(log)),(16,640))
        for row in x.to_dict('records'):
            self.assertAlmostEqual(row['fees'],COST[row['cost']]*row['turnover'])
            self.assertEqual(row['weeks'],40)

    def test_evidence(self):
        s=eligibility()
        self.assertIsNone(s['mt_net'])
        self.assertIsNone(s['algo_size'])
        self.assertEqual(s['algo_closed'],9)

    def test_fresh(self):
        head=','.join(HEADER)+'\n'
        sample=head+'2027-01-05T00:00:00Z,'+PIN+',0.01,-0.01\n'
        with self.assertRaises(ValueError):
            evaluate(StringIO(sample),START+WEEK-timedelta(seconds=1))
        r=evaluate(StringIO(sample),START+WEEK)
        self.assertIsNone(r['kelly'])
        with self.assertRaises(ValueError):
            evaluate(StringIO(sample.replace(',0.01,',',0.02,')),START+WEEK,r)
