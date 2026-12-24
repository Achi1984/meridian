import unittest
from run10 import walk,build,archive,reprice,SimpleNamespace,pd,np

class Checks(unittest.TestCase):
    def test_exact_quote(self):
        x=dict(factor=2,book=[8,[[100,1],[90,1]],[101,1]])
        b,k=walk(x)
        self.assertEqual(k,'ok')
        self.assertAlmostEqual(b['fill'],250/(2+50/90))
        self.assertAlmostEqual(b['qty']*b['fill'],250)
        x['book'][1].pop()
        self.assertEqual(walk(x)[1],'thin')

    def test_invalid(self):
        self.assertEqual(walk(dict(book=None))[1],'no_snapshot')
        self.assertEqual(walk(dict(book=[60001,[[100,4]],[101,1]],factor=1))[1],'delay')
        self.assertEqual(walk(dict(book=[10,[[100,4]],[100,1]],factor=1))[1],'invalid')

    def test_funding_after_entry(self):
        r=SimpleNamespace(entry=100)
        t=(r,np.ones((120,4)),np.r_[0,np.full(120,.01)],0,0)
        x=dict(rates=[[0,10,.01,100]])
        for delay,expected in [(5,.01*100/98),(11,0)]:
            v=reprice(t,dict(fill=98,delay=delay),x)
            self.assertAlmostEqual(v[2][-1],expected)
            self.assertEqual(v[1][0,0],98)
        self.assertEqual(t[1][0,0],1)

    def test_calendar(self):
        x=build()
        self.assertEqual(len(x),549)
        self.assertTrue((x[x.status=='prior'].signal>x[x.status=='prior'].launch).all())
        self.assertTrue(x.loc[x.status=='unmapped','earliest_d30'].isna().all())

    def test_results(self):
        s=pd.read_csv('summary.csv')
        t=pd.read_csv('results.csv')
        self.assertEqual(len(t),210)
        self.assertFalse(t.duplicated(['group','model','bps','omit','slip']).any())
        for group in ('confirmed','all'):
            for r in s[s.group==group].itertuples():
                z=pd.read_csv(group+'_'+r.model+'.csv')
                self.assertEqual(len(z),r.n)
                self.assertAlmostEqual(z.net.sum(),r.net,places=5)
                weeks=z.groupby(pd.to_datetime(z.day).dt.strftime('%G-%V')).net.sum()
                self.assertAlmostEqual(weeks.sum()-weeks.clip(lower=0).nlargest(5).sum(),r.ex5weeks,places=5)
            a,b=[pd.read_csv(group+'_'+name+'.csv') for name in ('paired','book')]
            pd.testing.assert_frame_equal(a[['coin','day','age']],b[['coin','day','age']])
            q=pd.read_csv('events.csv').set_index('coin')
            self.assertTrue((q.loc[b.coin].age.to_numpy()==b.age.to_numpy()).all())
