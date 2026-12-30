import unittest
from decimal import Decimal as D
from replay import breakdown, stress


class Breakdown(unittest.TestCase):
    def setUp(self):
        self.t = dict(entry=100, entryBar=1, exit=90, unverifiedFundingHours=[],
                      fees=dict(compound=2), funding=dict(compound=1), net=dict(compound=19))
        self.p = dict(entry=100, entryBar=1, unverifiedFundingHours=[], fundingComplete=True,
                      remainingQty=0, qty=2, pairedNetDifference=2, challengerRealizedNet=21,
                      legs=[dict(qty=1, fill=92, fees=1, funding=0),
                            dict(qty=1, fill=85, fees=2, funding=1)])

    def test_components_and_sign(self):
        row = breakdown(self.t, self.p)
        self.assertEqual(row, (3, -1, 0, 0, 2))
        self.assertEqual(list(stress([row, (0,0,-1,0,-1)])), [(1,1,-1,2),(2,0,-1,1)])

    def test_incomplete(self):
        for changes in (dict(legs=[]), dict(qty=3), dict(remainingQty=1), dict(entry=101),
                        dict(fundingComplete=False), dict(unverifiedFundingHours=[1]),
                        dict(entryBar=2), dict(legs=self.p['legs'][:1])):
            with self.assertRaises(ValueError):
                breakdown(self.t, dict(self.p, **changes))

    def test_journal(self):
        for field in ('pairedNetDifference', 'challengerRealizedNet'):
            with self.assertRaises(ValueError):
                breakdown(self.t, dict(self.p, **{field:D('0.01')}))
        with self.assertRaises(ValueError):
            breakdown(dict(self.t, net=dict(compound=18)), self.p)
