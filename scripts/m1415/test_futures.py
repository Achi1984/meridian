import unittest
from unittest.mock import patch
import futures


class FuturesTest(unittest.TestCase):
    def setUp(self):
        self.t = futures.CUTOFF - 100000
        self.book = dict(update=self.t/1000, bids=[dict(p='1',s=30),dict(p='.99',s=10)],
                         asks=[dict(p='1.01',s=12),dict(p='1.02',s=14)])

    def test_books(self):
        data=dict(ts=str(self.t), asks=[[1.01,12],[1.02,14]], bids=[[1,30],[.99,10]])
        self.assertEqual(futures.validate('gate',self.book,self.t+60000),
                         futures.validate('bitget',dict(code='00000',data=data),self.t+60000))

    def test_reject(self):
        for args in [dict(update=self.t-60001),dict(update=self.t+1),dict(asks=[]),
                     dict(bids=[dict(p=2,s=1),dict(p=1,s=1)]),
                     dict(bids=[dict(p=1,s=0),dict(p=.99,s=100)])]:
            with self.assertRaises(ValueError):
                futures.validate('gate',dict(self.book,**args),self.t)

    def test_reserved(self):
        with patch.object(futures,'now',return_value=futures.CUTOFF),patch.object(futures,'urlopen') as op:
            self.assertEqual(futures.sample('gate','ENA')['status'],'reserved')
            op.assert_not_called()
        with self.assertRaises(ValueError):
            futures.validate('gate',self.book,futures.CUTOFF)
