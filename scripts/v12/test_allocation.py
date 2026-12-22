import unittest

from allocation import allocate, _es, _kelly


class AllocationTest(unittest.TestCase):
    def test_alignment_and_integrity(self):
        for curves in ({}, {'a': [0], 'b': []}, {'a': [None]}, {'a': [True]},
                       {'a': [-1.01]}, {'a': [float('nan')]}, {'a': [float('inf')]}):
            with self.assertRaises(ValueError):
                allocate(curves)
        for start in (0, -1, float('nan'), True):
            with self.assertRaises(ValueError):
                allocate({'a': []}, start)
        for row in allocate({'a': []}).values():
            self.assertEqual((row['equity'], row['drawdown'], row['weights']), (1000., 0., [0.]))

    def test_warmup_and_sparse(self):
        rows = allocate({'a': [.1]*4 + [0.]*15 + [.01, .02]})
        for name in ('Equal', 'LS23', 'LS24', 'LS25'):
            self.assertEqual(rows[name]['daily'][:14], [0.]*14)
            self.assertTrue(rows[name]['diagnostics']['exploratory'])
        self.assertAlmostEqual(rows['Equal']['equity'], 1000*1.01*1.02)
        for name in ('LS24', 'LS25'):
            self.assertEqual(rows[name]['diagnostics']['eligible'], ['a'])
            self.assertEqual(allocate({'a': [0.]*19 + [.1, .2]})[name]['weights'], [0.])

    def test_joint_tail_and_fractional_boundary(self):
        self.assertAlmostEqual(_es([-.05, -.02] + [0.]*28, 5), .04)
        a = [-.1] + [0.]*19 + [.01]
        same = allocate({'a': a, 'b': a})['LS23']
        hedge = allocate({'a': a, 'b': [-x for x in a]})['LS23']
        self.assertAlmostEqual(same['diagnostics']['scale'], .1)
        self.assertAlmostEqual(same['equity'], 1001.)
        self.assertEqual(hedge['weights'], [.5, .5])
        self.assertEqual(hedge['equity'], 1000.)

    def test_kelly_and_thompson(self):
        # Optimal unscaled fraction for alternating +100%, -50% equals .5.
        self.assertAlmostEqual(_kelly([1., -.5]), .125)
        self.assertEqual(_kelly([.01, -.02]), 0.)
        rows = allocate({'bad': [.01]*15 + [-.2]*6, 'good': [.02]*21})
        self.assertEqual(rows['LS25']['weights'], [0., .4])
        self.assertAlmostEqual(rows['LS24']['weights'][1], .25)
        self.assertEqual(rows['LS24']['weights'][0], 0.)

    def test_tied_strategies_get_same_share(self):
        rows = allocate({'a': [.02]*15, 'b': [.02]*15})
        self.assertEqual(rows['LS25']['weights'], [.4, .4])
        self.assertAlmostEqual(rows['LS25']['diagnostics']['cash'], .2)

    def test_reproducibility_and_no_lookahead(self):
        curves = {str(i): [.03, -.01, .005*i]*24 for i in range(6)}
        full = allocate(curves)
        self.assertEqual(full, allocate(dict(reversed(list(curves.items())))))
        short = allocate({k: v[:41] for k, v in curves.items()})
        changed = allocate({k: v[:40] + [-.8] for k, v in curves.items()})
        for name, row in full.items():
            self.assertEqual(row['daily'][:41], short[name]['daily'])
            self.assertEqual(changed[name]['weights'], short[name]['weights'])
            self.assertLessEqual(sum(row['weights']), 1 + 1e-12)
            self.assertGreaterEqual(min(row['weights']), 0.)
            self.assertEqual(row['diagnostics']['history_days'], 60)

    def test_compounding_and_drawdown(self):
        row = allocate({'a': [0.]*14 + [.2, -.5, .25]}, 500.)['Equal']
        self.assertAlmostEqual(row['equity'], 375.)
        self.assertAlmostEqual(row['drawdown'], .5)
