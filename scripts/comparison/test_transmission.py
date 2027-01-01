import math
import unittest

from transmission import beta_corr, hac_p, holm, net_bp, samples


class TransmissionTest(unittest.TestCase):
    def test_intercept_and_direction(self):
        x = [0,1,3,7]
        y = [10-2*i for i in x]
        self.assertAlmostEqual(beta_corr(x,y)[0],-2.)
        self.assertAlmostEqual(beta_corr(y,x)[0],-.5)
        self.assertAlmostEqual(beta_corr(x,y)[1],-1.)

    def test_next_session_uses_target_open_not_gap(self):
        days = ['fri','mon','tue','wed']
        source = {'fri':(1,100),'sat':(1,300),'mon':(1,80),'tue':(1,100),'wed':(1,1000)}
        target = {'fri':(1,20),'mon':(1,20),'tue':(50,60),'wed':(60,30)}
        x,y,future = samples(source,target,days)
        self.assertEqual(len(future),2)
        self.assertAlmostEqual(x[0],-.2)
        self.assertAlmostEqual(x[1],.25)
        self.assertAlmostEqual(y[1],2)
        self.assertAlmostEqual(future[0],.2)
        self.assertAlmostEqual(future[1],-.5)

    def test_net_costs(self):
        self.assertEqual(net_bp(0,1.,25,1),0)
        self.assertAlmostEqual(net_bp(1,.1,10,1),1000-21)
        self.assertAlmostEqual(net_bp(-1,-.1,25,2),1000-2*(47.5+3))

    def test_hac_against_sum_of_squared_six_day_blocks(self):
        x = [1,-1,2,0,0,2,4,0,-1]
        a = [0]*5 + [v-sum(x)/len(x) for v in x] + [0]*5
        v = sum(sum(a[i:i+6])**2 for i in range(len(a)-5))/6
        self.assertAlmostEqual(hac_p(x),.5*math.erfc(sum(x)/math.sqrt(2*v)))
        self.assertEqual(hac_p([0]*8),1)

    def test_holm_and_minimum_sides(self):
        rows = [dict(p=p,short_n=30,long_n=30,short_2_bp=1,long_2_bp=1)
                for p in [.03,.01,.011]]
        rows[0]['short_n'] = 29
        rows[1]['long_2_bp'] = 0
        holm(rows)
        self.assertEqual([r['p_holm'] for r in rows],[.03]*3)
        self.assertEqual([r['passes_window'] for r in rows],[False,False,True])
