import unittest
from diagnose import counts,describe,guard,STEP


class Signals(unittest.TestCase):
    def test_arrival(self):
        t=1704067200000
        def event(at,recv,side):
            return dict(exchange='binance-futures',symbol='ALGOUSDT',timestamp=at*1000,
                        local_timestamp=recv*1000,side=side)
        end=t+16*STEP
        rows=[event(t,t,'sell'),event(t-1,t,'buy'),event(end-1,end,'sell'),event(end,end,'sell'),
              event(end-2,end-1,'buy')]
        self.assertEqual(counts(rows,t,end),(1,1))
        self.assertEqual(counts([],t,end),(0,0))

    def test_vwap_and_oi(self):
        v=[(10,11,100,1050,51)]*16
        self.assertEqual(describe(v,0.03)['vwap'],10.5)
        self.assertEqual(describe(v,0.03)['group'],'expansion')
        self.assertEqual(describe(v,-0.03)['group'],'contraction')
        self.assertEqual(describe(v,0.)['group'],'other')

    def test_ties(self):
        for row in [(10,11,100,1050,50),(10,11,100,1100,60),(11,11,100,1000,60)]:
            self.assertEqual(describe([row]*16,0.02)['group'],'other')

    def test_guardrails(self):
        with self.assertRaises(ValueError):describe([(1,1,1,1,1)]*15,1.)
        with self.assertRaises(ValueError):describe([(1,1,1,1,2)]*16,1.)
        with self.assertRaises(ValueError):counts([],1798758000000,1798758000001)
