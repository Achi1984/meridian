import unittest
from winners import screen,adjusted,historical,HERE
from crosswalk import scopes


def sample():
    cases=lambda: {k:dict(cost_multiplier=n,net=12-n,replay=12-n,passive=8,
                          ge=1,draws=10000) for k,n in [('base',1),('double',2)]}
    return dict(kind='synthetic',author='A',reviewer='B',registry_complete=True,
                archive_reproduced=True,rights_verified=True,prior_plan=True,
                identical_signals=True,costs_complete=True,risk_matched=True,
                power_justified=True,independent_raw_replay=True,risk_reviewed=True,
                trials=2,minimum_independent_signals=80,periods=[
                    dict(start=f'{y}-01-01',end=f'{y}-12-31',cases=cases(),
                         independent_signals=40) for y in [2024,2025]])


class Checks(unittest.TestCase):
    def test_closed(self):
        result=screen(sample())
        self.assertEqual(result['status'],'SYNTHETIC_ONLY')
        self.assertFalse(result['authorized'])

    def test_hard_veto(self):
        for k,v in sample().items():
            if v is True:
                p=sample()
                del p[k]
                self.assertIn(k,screen(p)['reasons'])

    def test_selection(self):
        self.assertEqual(adjusted(0,10000,10001),1)
        self.assertIn('0/base/selection',screen(sample()|dict(trials=251))['reasons'])
        for bad in (-1,True,10001):
            with self.assertRaises(ValueError):
                adjusted(bad,10000,1)

    def test_replay_and_cost(self):
        for key,val in [('net',8),('replay',10.02),('cost_multiplier',1)]:
            p=sample()
            p['periods'][1]['cases']['double'][key]=val
            self.assertEqual(screen(p)['status'],'BLOCKED')

    def test_coverage(self):
        self.assertIn('reviewer',screen(sample()|dict(reviewer=' a '))['reasons'])
        self.assertIn('sample',screen(sample()|dict(minimum_independent_signals=81))['reasons'])

    def test_cutoff(self):
        for bad in ['2026-12-01','2027-01-01']:
            p=sample()
            p['periods'][1]['end']=bad
            with self.assertRaises(ValueError):
                screen(p)
        with self.assertRaises(ValueError):
            screen(sample()|dict(kind='production'))

    def test_frozen_audit(self):
        a=historical(HERE.parent/'audit-20261227')
        self.assertEqual(a['RE134']['net_wins'],0)
        self.assertEqual(len(a['M19183']['nonpositive']),2)
        self.assertFalse(a['authorized'])

    def test_tags(self):
        self.assertEqual(list(scopes('M19.181–183 RE01-02')),['M19.181','M19.182','M19.183','RE01','RE02'])
