from datetime import timedelta
import unittest
from attribution146 import consolidate, day, summary, totals


class Attribution(unittest.TestCase):
    def setUp(self):
        self.t=1645402500000
        self.prices={day(self.t)-timedelta(days=i):100 for i in range(1,201)}
        self.sale=dict(entry=self.t,sleeve='algo',symbol='ALGO',
                       net=5,fees=1,funding=-2,gross=4)

    def test_partial_and_simultaneous(self):
        other=dict(self.sale,sleeve='long',symbol='ETH')
        rows=list(consolidate([self.sale]*3+[other],self.prices))
        self.assertEqual([x['net'] for x in rows],[15,5])
        pair, = (r for r in summary(rows) if r[:3]==['all','pair','all'])
        self.assertEqual(pair[3:],[2,0,16,4,-8,20,10])

    def test_funding_sign(self):
        with self.assertRaises(ValueError):
            totals([dict(self.sale,funding=2)])

    def test_previous_day_only(self):
        self.prices[day(self.t)] = 99999
        rows = list(consolidate([self.sale],self.prices))
        self.assertEqual(rows[0]['regime'],'at_or_above')
        self.prices[day(self.t)-timedelta(days=1)] = 99
        rows = list(consolidate([self.sale],self.prices))
        self.assertEqual(rows[0]['regime'],'below')

    def test_cutoff(self):
        with self.assertRaises(ValueError):
            list(consolidate([dict(self.sale,entry=1796083200000)],self.prices))
