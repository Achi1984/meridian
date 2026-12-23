import unittest
from analyze import funding,stats,summarize


class Checks(unittest.TestCase):
    def test_funding(self):
        obs=[-60,100,101,[[-28800,8,.01],[0,8,.001],[28800,8,.02]]]
        self.assertAlmostEqual(funding(obs,{'0':110}),11)
        self.assertIsNone(funding(obs,{}))
        obs[3].pop(1)
        self.assertIsNone(funding(obs,{}))

    def test_no_settlement(self):
        self.assertEqual(funding([1,100,101,[[0,8,.1],[28800,8,.1]]],{}),0)

    def test_top_five(self):
        r=stats([dict(side=1,net=i,stress=i-1) for i in range(6)])
        self.assertEqual(r['stress_ex5'],-1)
        self.assertFalse(r['passed'])

    def test_zero_on_skips(self):
        x=dict(day='2026-04-07',direction='continue',market='NQ',net=2,stress=1,
               strict=True,side=1)
        rows=summarize([dict(x,rule='plain'),dict(x,rule='eth_base'),
                        dict(x,rule='plain',day='2026-04-08',net=-4)])
        r=next(r for r in rows if r['rule']=='eth_base' and r['period']=='2026')
        self.assertEqual(r['delta_per_opportunity'],2)
