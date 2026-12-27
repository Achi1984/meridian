import unittest
import numpy as np
import pandas as pd
import experiment121 as e


def synthetic(n=40,fall=False):
    dates = pd.bdate_range('2018-01-02',periods=n)
    calendar = pd.date_range(dates[0],dates[-1])
    c = np.ones((n,3))*100
    if fall:
        c[2:] *= .8
    return (dates,dates.get_indexer(calendar),c.copy(),c,np.zeros(n),np.zeros(len(calendar)),
            np.ones(len(calendar)),{0:(1.,1.,0.,0.,.1,.2)})


class RE130(unittest.TestCase):
    def test_change_priority(self):
        self.assertTrue(e.decide(1.,.75,[.25]*3))
        self.assertFalse(e.decide(.75,.75,[.26]*3))
        self.assertTrue(e.decide(.75,.75,[.30,.25,.25]))

    def test_correlation(self):
        x = np.arange(63.)
        self.assertAlmostEqual(e.average(np.stack([x,x,-x],axis=1)),-1/3)
        self.assertEqual(e.instructions('RE126',(.25,.5,1,25,.4,.3)),(.25,50))
        self.assertEqual(e.instructions('RE126',(1,.5,0,0,.4,.4)),(1,0))

    def test_btc(self):
        np.testing.assert_equal(e.exposure([1.,.75,.25],[0,1,1]),[0.,37.5,12.5])

    def test_pause(self):
        for lag in (1,2):
            data = synthetic(fall=True)
            result = e.simulate(data,'RE127','base',lag)
            log = result[6]
            self.assertEqual([x[1] for x in log],['signal','exit','return'])
            self.assertEqual(log[0][0],data[0][2].date())
            self.assertEqual(log[1][0],data[0][2+lag].date())
            self.assertEqual(log[2][0],data[0][2+lag+21].date())

    def test_cash_transfer(self):
        data = synthetic()
        data[6][5:] = 2.
        data[-1][10] = (1.,1.,0.,0.,0.,0.)
        # Change the calendar year of the second execution without a BTC purchase.
        dates = data[0].copy()
        dates = dates[:10].append(dates[10:]+pd.DateOffset(years=1))
        data = (dates,*data[1:])
        x = e.simulate(data,'RE124','base',1)
        y = e.simulate(data,'RE88','base',1)
        self.assertGreater(x[5],45.)
        self.assertAlmostEqual(x[1]+x[2],y[1]+y[2],places=6)

    def test_flow(self):
        np.testing.assert_allclose(e.index(np.array([1100.,1200.,1080.]),np.array([100.,100.,0.])),[1000.,1000.,900.])

    def test_equal_funding(self):
        a = pd.read_csv('savings.csv')
        self.assertEqual(set(a.paid),{6900.,9200.})
        self.assertTrue(a.groupby('era').paid.nunique().eq(1).all())
        np.testing.assert_allclose(a.final-a.paid,a.profit,atol=1e-6)

    def test_no_ranking_with_deposits(self):
        x = pd.read_csv('combined.csv')
        self.assertTrue(x.cases.eq(8).all())
        self.assertEqual(len(x),41)
        self.assertEqual(len(pd.read_csv('scores.csv')),96)
