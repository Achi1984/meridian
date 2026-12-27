import unittest
import pandas as pd
import numpy as np
import run,engine as e


class Replay(unittest.TestCase):
    def test_fee_induced_sale(self):
        values = np.array([250.,150.,150.])
        w = np.full(3,.25)
        post = e.solve(values,450.,w,.0003,.35)
        self.assertAlmostEqual(1000-post,1.05+.0003*np.abs(post*w-values).sum())

    def test_no_trade(self):
        self.assertEqual(e.solve(np.full(3,250.),250.,np.full(3,.25),.0003,.35),1000.)

    def test_monthly(self):
        row = (.5,.75,1,0,.2,.2)
        self.assertEqual(e.instructions('RE131',row),(1.,None))
        self.assertEqual(e.instructions('RE134',row),(.25,50))
        self.assertEqual(e.instructions('RE135',row),(.75,37.5))
        self.assertEqual(e.instructions('RE135',(.5,.25,0,0,.4,.2)),(.25,12.5))

    def test_internal(self):
        self.assertEqual(e.transfer('RE133',False,0,10.),(0,0))
        self.assertEqual(e.transfer('RE133',False,1,10.),(10,10))
        self.assertEqual(e.transfer('RE133',True,1,10.),(10,0))
        self.assertEqual(e.transfer('RE131',True,0,10.),(10,0))

    def test_resume_uses_available_signal(self):
        data = synthetic(fall=True)
        data[-1][25] = (.25,1.,0.,0.,.1,.2)
        data[3][25:] *= 1.1
        data[2][26:] *= 1.1
        eq,_,_,orders,_,_,log,*_ = e.simulate(data,'RE127','base',2)
        self.assertEqual(log[-1][0],data[0][25].date())
        self.assertTrue(1.02<eq.iloc[25]/eq.iloc[24]<1.025)
        self.assertEqual(orders,12)

    def test_crisis(self):
        eq = pd.Series([1100.,880.,990.],index=pd.to_datetime(['2021-12-31','2022-01-03','2022-01-04']))
        np.testing.assert_allclose(run.crisis(eq,'2022-01-01','2022-12-31'),[-10.,20.])

    def test_savings(self):
        x = pd.read_csv('savings.csv')
        self.assertEqual(len(x),32)
        self.assertTrue(x.groupby('era').paid.nunique().eq(1).all())
        np.testing.assert_allclose(x.profit,x.final-x.paid,atol=1e-6)

    def test_coverage(self):
        x = pd.read_csv('scores.csv')
        self.assertEqual(len(x),96)
        self.assertTrue(x.groupby('model').size().eq(8).all())
        self.assertEqual(len(pd.read_csv('combined.csv')),45)
        self.assertTrue(pd.read_csv('changes.csv').empty)
        self.assertLessEqual(pd.read_csv('targets.csv').first_open.max(),'2026-11-30')
def synthetic(n=40,fall=False):
    dates = pd.bdate_range('2018-01-02',periods=n)
    calendar = pd.date_range(dates[0],dates[-1])
    c = np.ones((n,3))*100
    if fall:
        c[2:] *= .8
    return (dates,dates.get_indexer(calendar),c.copy(),c,np.zeros(n),np.zeros(len(calendar)),
            np.ones(len(calendar)),{0:(1.,1.,0.,0.,.1,.2)})


