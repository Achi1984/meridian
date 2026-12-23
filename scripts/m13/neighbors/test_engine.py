"""Synthetic accounting and chronology checks, no market files needed."""
import unittest
from types import SimpleNamespace
from datetime import date,timedelta
import numpy as np
from engine import simulate,position


def sample(side=-1,coin='X'):
    s=SimpleNamespace(side=side,coin=coin,day=date(2023,1,1),price=np.ones(7201),
                      funding=np.zeros(7201),vol=.1,stop=(100,.95,'time'),
                      part=80,alarm=10,oi=-1.)
    s.price[[10,70,80]]=[.97,.99,.89]
    return s


class EngineTests(unittest.TestCase):
    def test_long_and_short_risk(self):
        for side in (-1,1):
            s=sample(side)
            s.part=None
            s.stop=(100,1-side*.1,'stop')
            for bp in (10,20):
                r,t=simulate([s],{},bp,'plain')
                self.assertAlmostEqual(t[0]['planned'],5)
                self.assertAlmostEqual(r['net'],-5)

    def test_partial_signs(self):
        s=sample(1)
        s.price[80]=1.12
        s.funding[80:]=.003
        s.funding[100:]=.005
        r,t=simulate([s],{},10,'reduce')
        x=t[0]
        self.assertIsNone(x['reduced'])
        self.assertAlmostEqual(x['funding']/x['amount'],-.004)
        self.assertAlmostEqual(x['net']/x['amount'],.035-.004-.001*(1+.5*(1.12+.95)))

    def test_restore_and_later_partial(self):
        s=sample()
        for k in [10,70,80,100]: s.funding[k:]+=.001
        p=position(s,0,1,.001,'oi')
        self.assertEqual(p.events,dict(partial=80,reduced=10,restored=70))
        self.assertAlmostEqual(p.funding[100],.003)
        self.assertAlmostEqual(p.fees[100],.001*(1+.5*(.97+.99+.89+.95)))
        self.assertAlmostEqual(p.pnl[100],.5*((1-.97)+(.99-.89)+(1-.95))+.003-p.fees[100])
        np.testing.assert_allclose(p.ratios[[9,10,70,80]],[1,.485,.99,.445])

    def test_no_extra_risk(self):
        for price in (.96,.971,1.,1.02):
            s=sample()
            s.price[70]=price
            _,trades=simulate([s],{},10,'reduce')
            x=trades[0]
            self.assertIsNone(x['partial'])
            self.assertIsNone(x['restored'])
            self.assertEqual(x['reduced'],10)
        s=sample()
        s.funding[10:]=-.02
        self.assertIsNone(position(s,0,1,.001,'reduce').events['restored'])

    def test_missing_oi(self):
        for oi in [None,np.nan,0,1]:
            s=sample()
            s.oi=oi
            self.assertIsNone(position(s,0,1,.001,'oi').events['reduced'])

    def test_priority_and_early_close(self):
        s=sample()
        s.part=10
        self.assertIsNone(position(s,0,1,.001,'oi').events['reduced'])
        s.part=70
        self.assertIsNone(position(s,0,1,.001,'oi').events['restored'])
        s.stop=(10,1.15,'stop')
        self.assertIsNone(position(s,0,1,.001,'oi').events['reduced'])
        s=sample()
        s.price[2]=2
        r,t=simulate([s],{},10,'reduce')
        self.assertEqual(t[0]['reason'],'day')
        self.assertIsNone(t[0]['reduced'])

    def test_combined_correlation_and_missing(self):
        a,b=sample(),sample(1,'B')
        history={(s.coin,s.day-timedelta(days=i)):100.+i for s in (a,b) for i in range(1,32)}
        self.assertEqual(simulate([a,b],history,10,'plain')[0]['correlation'],1)
        self.assertEqual(simulate([a,b],{},10,'plain')[0]['missing_corr'],1)
        self.assertEqual(simulate([],{},10,'plain')[0]['net'],0)


if __name__=='__main__': unittest.main()
