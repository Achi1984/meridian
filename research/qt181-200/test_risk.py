import unittest
import numpy as np
from risk195 import mark, orders, replay


def event(i,coin='ALGO',h=2,f=.2,end=0.):
    return (i,coin,h,30,f,np.r_[np.zeros(h),end])


class RiskTest(unittest.TestCase):
    def test_strict_training(self):
        at=np.arange(1,70,2)
        p=np.arange(100.,180.)
        out=orders({'ALGO':p},{'ALGO':np.zeros_like(p)},{('ALGO',2):at},7)
        self.assertEqual(out[30][3:5],(29,0.))
        self.assertAlmostEqual(out[31][4],.125)
        changed=p.copy()
        changed[at[31]:]=95.
        again=orders({'ALGO':changed},{'ALGO':np.zeros_like(p)},{('ALGO',2):at},7)
        self.assertEqual(out[31][4],again[31][4])

    def test_fees_and_funding(self):
        gross=mark(np.array([98.,100.,99.,103.]),np.array([0.,.9,.92,.95]),1,2,7)
        self.assertAlmostEqual(gross[0],-.0007)
        self.assertAlmostEqual(gross[-1],(3-.05-.0007*203)/100)

    def test_priority_and_cap(self):
        events=[event(1),event(1,h=4),event(1,'ICP')]
        log,_=replay(events,True)
        self.assertEqual(log.reason.tolist(),['full','duplicate','partial'])
        np.testing.assert_allclose(log.usd,[200,0,50])
        raw,_=replay(events,False)
        np.testing.assert_allclose(raw.usd,[200,200,200])

    def test_day_loss_and_reset(self):
        events=[event(1,end=-.06),event(4),event(1441)]
        log,_=replay(events,True)
        self.assertEqual(log.reason.tolist(),['full','daily','full'])

    def test_halt_does_not_cancel(self):
        open1=event(1)
        events=[(*open1[:-1],np.array([0.,-.6,.01])),event(3),event(1441)]
        log,equity=replay(events,True)
        self.assertEqual(log.reason.tolist(),['full','drawdown','drawdown'])
        self.assertAlmostEqual(equity[-1],1002)

    def test_exit_release_vs_lookahead(self):
        log,_=replay([event(1,end=.1),event(3)],True)
        self.assertEqual(log.usd.tolist(),[200,200])
