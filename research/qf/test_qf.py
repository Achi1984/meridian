import unittest
import math
import itertools
from regimes import filter_regimes
from report import build


class QF(unittest.TestCase):
    def test_exact_enumeration(self):
        x = [.04, -.005, .02, 0]
        rows = filter_regimes(x)
        for t, row in enumerate(rows,1):
            weights = [0.,0.]
            for states in itertools.product(range(2),repeat=t):
                w = .5
                for i,s in enumerate(states):
                    sigma = [.01,.03][s]
                    w *= math.exp(-.5*(x[i]/sigma)**2)/sigma
                    if i:
                        w *= .95 if states[i-1]==s else .05
                weights[s] += w
            self.assertAlmostEqual(row['filtered_high'],weights[1]/sum(weights))
            self.assertEqual(filter_regimes(x[:t]),rows[:t])

    def test_invalid(self):
        for x in [[],[float('nan')],[-1],[[1]]]:
            with self.assertRaises(ValueError):
                filter_regimes(x)

    def test_ts41_reconciliation(self):
        data = build()['historical_weekly']
        for k, expected in [('residual',[1637.80,1321.55,630.96]),('raw',[1183.31,938.65,478.94])]:
            for scenario, usd in zip(['base','double_cost','without_best_five'], expected):
                self.assertAlmostEqual(data[k][scenario]['end_usd'],usd,places=2)
        self.assertAlmostEqual(data['residual']['base']['observed_drawdown'],.479601,places=5)
