import unittest
import numpy as np
import pandas as pd
from risk160 import (check_previous, compare_windows, summary, rebalance,
                     joint, weekly, orders, read, history)


class RiskChecks(unittest.TestCase):
    def test_windows(self):
        d=compare_windows()
        self.assertEqual(len(d),452)
        self.assertEqual(len(summary(d)),16)
        self.assertTrue(np.isfinite(d.filter(regex='^RE').to_numpy()).all())

    def test_prior_close(self):
        p=pd.read_csv('daily.csv.gz',parse_dates=['date'])
        d=p.query('era=="late" and cost=="base" and lag==1').set_index('date')[['RE81','RE134']]
        targets=orders(d)
        at=targets.index[2]
        before=d.loc[d.index<at].iloc[-64:].values
        sigma=np.std(before[1:]/before[:-1]-1,axis=0,ddof=1)*np.sqrt(252)
        d.loc[at:]*=2
        np.testing.assert_allclose(orders(d).loc[at],np.minimum(1,.05/sigma))

    def test_reference(self):
        d=pd.DataFrame({'id':[1,2],'value':[1.,2.]})
        for bad in (d.iloc[:1],d.assign(value=0),d.assign(id=1)):
            with self.assertRaises((ValueError,AssertionError)):
                check_previous(d,bad,['id'],['value'])

    def test_turnover(self):
        for prior in (np.zeros(2),np.array([250.,0.]),np.array([0.,400.])):
            w=np.array([.15,.1])
            val,cost=rebalance(1000,prior,w,.0025)
            self.assertAlmostEqual(cost,.0025*abs(prior-val).sum())
            np.testing.assert_allclose(val,w*(1000-cost))
        with self.assertRaises(ValueError):
            rebalance(1000,np.zeros(2),np.array([.1,.2]),.001)

    def test_embargo(self):
        d=read('marks').query('cost=="base" and lag==1').copy()
        d.index=pd.to_datetime(d.entry,utc=True)
        d['residual']=history()['residual'].net
        a=pd.DataFrame(weekly(d,'base',1))
        d.iloc[12:,d.columns.get_loc('RE134')]+=.2
        b=pd.DataFrame(weekly(d,'base',1))
        for t in (a,b):
            self.assertEqual(t.known.min(),12)
        np.testing.assert_allclose(a[a.known==12][['re134','residual']],
                                   b[b.known==12][['re134','residual']])
        with self.assertRaises(ValueError):
            weekly(d.iloc[1:],'base',1)

    def test_balance(self):
        d,log=joint()
        np.testing.assert_allclose(d.end_usd,1000+d.re134_usd+d.residual_usd-d.fees_usd)
        for _,g in log.groupby(['cost','lag']):
            a,b=[g[g.method==m] for m in ['joint_quarter','discounted']]
            np.testing.assert_allclose(b[['re134','residual']].values,
                  a[['re134','residual']].values*(a.known/(a.known+30)).values[:,None])
            self.assertTrue((b.re134+b.residual<=.25).all())
            self.assertTrue((a.paid>=0).all())
