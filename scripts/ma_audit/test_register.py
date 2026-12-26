import math
import unittest
from register import build, dsr, holm, table, verify_family, sources


class RegistryTests(unittest.TestCase):
    def test_inventory(self):
        rows, summary = build()
        self.assertEqual(len(rows), 1952)
        self.assertEqual(summary['exact_copies'], 2)
        self.assertEqual(summary['m13_holm_hits'], ['7-flat-short'])
        self.assertIsNone(summary['global_dsr'])
        self.assertIsNone(summary['global_holm'])

    def test_source_pins(self):
        with self.assertRaises(ValueError):
            table('m1594/results.csv', '0'*64)

    def test_step_down_ties_and_cap(self):
        self.assertEqual(holm([.02, .01, .01, .99]), [.04, .04, .04, .99])
        self.assertEqual(holm([.8, .9]), [1., 1.])

    def test_invalid_probability(self):
        for x in (math.nan, math.inf, -.1, 1.1):
            with self.assertRaises(ValueError):
                holm([x])

    def test_incomplete_family(self):
        def read(name):
            path = 'm13/registry/' + name + '.csv'
            return table(path, sources()[path])
        with self.assertRaises(ValueError):
            verify_family(read('registry')[:-1], read('repeats'))

    def test_zero_mean_reference(self):
        # Symmetric zero mean: z = -0.1 * sqrt(3) * gamma * Phi^-1(1-1/(2e)).
        value = dsr([-1, 1, -1, 1], independent_trials=2, sharpe_sd=.1)
        self.assertAlmostEqual(value, .4641, delta=.0002)

    def test_dsr_selection_and_scale(self):
        x = [-.02, .03, -.01, .04, .01, .06]
        def score(v, n):
            return dsr(v, independent_trials=n, sharpe_sd=.15)
        self.assertGreater(score(x, 2), score(x, 100))
        self.assertAlmostEqual(score(x, 10), score([100*t for t in x], 10))

    def test_no_assumed_trials(self):
        for n, sd in [(None, .1), (2, 0), (1, .2), (10, math.nan)]:
            with self.assertRaises(ValueError):
                dsr([-1, 0, 1, 2], independent_trials=n, sharpe_sd=sd)
