from dataclasses import replace
from math import nan
from unittest import TestCase
from winners120 import assess, Evidence, drawdown, hac_t


class WinnersTests(TestCase):
    def setUp(self):
        self.path = [1000 + k + (k%3)*.1 for k in range(181)]
        self.base = [1000 - k*.5 + k%2 for k in range(181)]
        self.proof = Evidence(complete_costs=True, unseen=True, trial_registry_complete=True,
                              independent_review_pass=True, forward_days=28, forward_net=1,
                              risk_checks_pass=True)

    def test_positive_and_trial_adjustment(self):
        one = assess('a',self.path,self.base,1,self.proof)
        many = assess('a',self.path,self.base,32,self.proof)
        self.assertEqual(many['verdict'],'pass')
        self.assertAlmostEqual(one['threshold'],3)
        self.assertGreater(many['threshold'],one['threshold'])

    def test_missing_evidence(self):
        self.assertEqual(assess('a',self.path,self.base,32)['verdict'],'reject')
        for field in ('complete_costs','unseen','trial_registry_complete',
                      'independent_review_pass','risk_checks_pass','forward_days','forward_net'):
            proof = replace(self.proof,**{field:0})
            self.assertEqual(assess('a',self.path,self.base,32,proof)['verdict'],'reject',field)

    def test_no_edge(self):
        r = assess('a',self.path,self.path,32,self.proof)
        self.assertEqual(r['failed'],'excess_t net drawdown')
        self.assertIsNone(hac_t([0]*100))

    def test_bad_paths(self):
        for bad in (self.path[:-1], self.path[:-1]+[nan], self.path[:-1]+[0]):
            with self.assertRaises(ValueError):
                assess('a',bad,self.base,1,self.proof)

    def test_dependence_and_daily_drawdown(self):
        x = [0.002 if k%30 < 15 else -0.001 for k in range(180)]
        self.assertLess(hac_t(x),hac_t(x,0))
        self.assertAlmostEqual(drawdown([100,110,88,103]),20)
