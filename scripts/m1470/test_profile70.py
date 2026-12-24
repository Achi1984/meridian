import unittest
from profile70 import oi_group, profile, metrics


class TestProfile(unittest.TestCase):
    def test_unknowns_and_boundaries(self):
        r = dict(oi65='10', oi5='10', funding='.001')
        self.assertEqual(oi_group(r), 'blocked')
        for change in (dict(oi5=11), dict(funding=0), dict(funding=-.01)):
            self.assertEqual(oi_group(r | change), 'allowed')
        for change in (dict(oi65=''), dict(oi5=None), dict(oi5=0), dict(oi65=-1),
                       dict(funding='nan'), dict(oi65='inf')):
            self.assertEqual(oi_group(r | change), 'unknown')

    def test_calendar_and_partitions(self):
        r = dict(coin='X', basket='new', t=1735689600, net='15', amount='500',
                 oi65=1, oi5=1, funding=.01, exhaust='0')
        early = r | dict(t=r['t']-900, net=-10, oi5='', exhaust='1')
        p = {(x['sample'],x['rule'],x['status']): x for x in profile([r,early])}
        self.assertEqual(p['new','oi','blocked']['big_wins'], 1)
        self.assertEqual(p['new_pre2025','oi','unknown']['net'], -10)
        self.assertEqual(p['new_2025plus','exhaust','allowed']['mean_per1000'], 30)
        self.assertEqual(p['new','exhaust','blocked']['ex5'], -10)
        with self.assertRaises(ValueError):
            profile([r,r])
        with self.assertRaises(ValueError):
            profile([r | dict(t=1796083200)])

    def test_weekly_not_individual(self):
        rows = [(i,i,i) for i in range(1,7)] + [(6,-9,-9)]
        self.assertEqual(metrics(rows,101)['ex5'], -3)
