import unittest
from profile55 import profile


class ProfileTest(unittest.TestCase):
    def setUp(self):
        self.weeks = [dict(basket='old', week=f'2025-{i:02d}', pause7=pnl,
                           btc=i/100, positive=i, total=10)
                      for i,pnl in enumerate((2,-3,8,7,6,5,4,0), 1)]
        self.fills = [dict(basket='old', week=w['week'], coin='A', t=i, net=w['pause7'],
                           turnover=1000, vol=.03, funding='')
                      for i,w in enumerate(self.weeks) if w['pause7']]

    def test_grouping(self):
        rows = profile(self.weeks, self.fills)
        self.assertEqual(len(rows), 8)
        self.assertEqual([x['net'] for x in rows[:3]], [30, 2, -3])
        self.assertEqual(rows[3]['week'], '2025-03')
        self.assertIsNone(rows[0]['median_funding'])
        self.assertEqual(rows[0]['median_prior_breadth'], .5)

    def test_distinct_weights(self):
        self.fills[2]['net'] = 1
        self.fills.append(dict(self.fills[2], coin='B', net=7, funding=0))
        rows = profile(self.weeks, self.fills)
        self.assertEqual(rows[0]['median_prior_btc'], .05)
        self.assertEqual(rows[3]['dominant_coin'], 'B')
        self.assertEqual(rows[3]['funding_coverage'], .5)
        self.assertEqual(rows[3]['median_funding'], 0)

    def test_match(self):
        with self.assertRaises(ValueError):
            profile(self.weeks, self.fills[1:])
        with self.assertRaises(ValueError):
            profile(self.weeks, self.fills*2)
