import unittest
from unittest.mock import Mock
from decimal import Decimal as D
from forward_pair_funding import funding, paired, macd_pairs, Venue

H = 3600000
class FundingTest(unittest.TestCase):
    def setUp(self):
        self.venue = Mock(rates={H:D('.001'), 9*H:D('.001'), 17*H:D('0')})
        self.venue.marks.return_value = (D(100),D(102))
    def test_signed_and_assessment_boundary(self):
        for side, expected in ((1,('-0.204','-0.200')),(-1,('0.200','0.204'))):
            self.assertEqual(funding(self.venue,2*H,10*H,side,D(2))[:2],tuple(map(D,expected)))
        self.assertEqual(funding(self.venue,9*H+123,10*H,1,D(2))[:2],(D('-.204'),D(0)))
        self.venue.rates[9*H] = D('-.001')
        self.assertEqual(funding(self.venue,2*H,10*H,1,D(2))[:2],(D('.200'),D('.204')))
    def test_verified_zero_and_absent_evidence(self):
        self.assertEqual(funding(self.venue,2*H,3*H,1,D(2)),(D(0),D(0),[]))
        self.venue.marks.assert_not_called()
        self.assertIsNone(funding(self.venue,20*H,21*H,1,D(2)))
        self.venue.marks.return_value = None
        self.assertIsNone(funding(self.venue,2*H,10*H,1,D(2)))
    def test_aggregate_requires_every_closed_pair(self):
        a=(1,D(2),2*H,3*H,D(2))
        good=paired([(1,a,None)],self.venue)
        self.assertEqual(good['controlNetRange'],['2','2'])
        self.assertEqual(good['challengerNetRange'],['0','0'])
        mixed=paired([(1,a,a),(2,(1,D(1),19*H,20*H,D(4)),None)],self.venue)
        self.assertEqual(mixed['fundingCoveredPairs'],1)
        self.assertIsNone(mixed['controlNetRange'])
    def test_stress_qty_and_correlated_arms(self):
        q1={'ask':100,'bid':99,'observedAt':2*H}
        q2={'ask':105,'bid':104,'observedAt':10*H}
        event={'entry':q1,'exit':q2,'side':1,'accepted':True,'signalClose':2*H}
        rules={'feePerSide':0.0008,'adverseImpactPerSide':0.0005,'exposureUSDT':100}
        cases=[list(macd_pairs({'intervals':[event]},rules,m))[0] for m in (1,2)]
        self.assertLess(cases[1][1][1],cases[0][1][1])
        self.assertLess(cases[1][1][-1],cases[0][1][-1])
        self.assertEqual(paired(cases,self.venue)['controlNetRange'],paired(cases,self.venue)['challengerNetRange'])
    def test_exact_minute_history_only(self):
        v=Venue('BTC','SWAP','www.okx.com',False)
        v.read=Mock(return_value=[[str(H),'100','103','99','102','1']])
        self.assertEqual(v.marks(H),(D(99),D(103)))
        self.assertIsNone(v.marks(H+1))
        v.read.return_value=[['0','100','103','99','102','1']]
        self.assertIsNone(v.marks(2*H))
