import unittest
import numpy as np
from stability import blocks,quarters,fraction,path_metrics,analyze,simulate
from portfolio import pairs,targets,weights,rebalance,schedule,scenario


class Stability(unittest.TestCase):
    def test_blocks(self):
        x=blocks(11,2000)
        np.testing.assert_array_equal(x,blocks(11,2000))
        self.assertEqual(x.shape,(2000,11))
        for i in [0,3,6,9]:
            self.assertTrue(((x[:,i+1]-x[:,i])%11==1).all())

    def test_quarter(self):
        x=np.array([[.5,-.4],[0,0],[.01,.02],[-.2,.1]])
        np.testing.assert_allclose(quarters(x),[fraction(r)/4 for r in x],atol=1e-12)

    def test_drawdown(self):
        e,d=path_metrics([[-.1,.2,-.25],[0,0,0]])
        np.testing.assert_allclose(e,[.81,1])
        np.testing.assert_allclose(d,[.25,0])
        self.assertEqual(simulate([[.1],[.1]],['x']),[])

    def test_bad_values(self):
        for x in [np.nan,-1,np.inf]:
            for f in [weights,path_metrics,quarters]:
                with self.assertRaises(ValueError):
                    f([[x,0.]])

    def test_accounts(self):
        a,b=analyze()
        self.assertEqual((len(a),len(b)),(155,21))
        self.assertEqual((a.eligible.sum(),a.zero_pct.notna().sum()),(306,(a.closed.ge(3)&a.full.notna()).sum()))
        self.assertTrue(a.loc[a.status!='diagnostic','timing_net'].isna().all())
        g=a.dropna(subset=['timing_net'])
        np.testing.assert_allclose(g.scaled_same_trades-g.equal_size_net,g.timing_net,atol=1e-7)


class Portfolio(unittest.TestCase):
    def test_both_negative(self):
        np.testing.assert_allclose(weights([[-.1,-.05],[-.01,-.03]]),[0,0])

    def test_interior_and_boundary(self):
        np.testing.assert_allclose(weights([[.5,0],[-.4,0],[0,.5],[0,-.4]]),[.25,.25],atol=1e-8)
        np.testing.assert_allclose(weights([[.2,-.1],[-.1,.2]]),[.5,.5],atol=1e-8)
        np.testing.assert_allclose(weights([[.2,.1],[.1,.05]]),[1,0])

    def test_identical(self):
        r=np.array([[.1,.1],[.05,.05]])
        self.assertTrue(np.allclose(targets(r).sum(axis=1),.25))

    def test_fee_and_sale(self):
        v,c,f=rebalance(np.zeros(2),1000,np.array([.1,.15]),.0025)
        self.assertAlmostEqual(v.sum()+c+f,1000)
        self.assertAlmostEqual(f,v.sum()*.0025)
        z,c2,f2=rebalance(v,c,np.zeros(2),.0025)
        self.assertAlmostEqual(c2,1000-f-f2)
        with self.assertRaises(ValueError):
            rebalance(v,c,np.array([.21,.1]),.0025)

    def test_no_future(self):
        _,nav=next(pairs())
        plan=schedule(nav)
        i=min(plan)
        revised=nav.copy()
        revised.iloc[i:,0]*=2
        np.testing.assert_array_equal(plan[i],schedule(revised)[i])
        with self.assertRaises(ValueError):
            schedule(nav.drop(nav.index[nav.index.to_period('M')==nav.index[60].to_period('M')]))

    def test_compounding(self):
        n=0
        for (_,cost,_),nav in pairs():
            summary,orders,stress,r=scenario(nav,cost)
            np.testing.assert_allclose(1000*np.prod(1+r,axis=0),[s['end_usd'] for s in summary])
            self.assertTrue(all(o['re134']+o['re81']<=.25000000001 for o in orders))
            self.assertTrue(all(o['final'] or o['signal']<o['date'] for o in orders))
            for s in summary:
                self.assertAlmostEqual(s['fees'],sum(o['fee'] for o in orders if o['method']==s['method']))
            n+=1
        self.assertEqual(n,8)

    def test_priority_gaps(self):
        from priorities import report
        r=report()
        self.assertIsNone(r['algo_forward_size'])
        self.assertIsNone(r['common_portfolio_with_paper'])
        self.assertIsNone(r['mt']['corrected_net'])
        self.assertEqual(r['algo_sensitivity']['model']['n'],9)
