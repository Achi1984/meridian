import json
import unittest

from gates import evaluate


def row(coin='ETH', idea='lag', variant='maker-fixed-raw', **kw):
    return dict(dict(coin=coin, idea=idea, variant=variant, window='early',
                     n=70, days=14, net=100, stress=80, ex_best=60, dd=40, pf=2), **kw)


class AllocationTests(unittest.TestCase):
    def test_late_losses_do_not_change_weights(self):
        rows = [row(), row('SOL', ex_best=50)]
        late = [row(window='late', net=-20, stress=-30, ex_best=-50),
                row('SOL', window='late', net=300)]
        result = evaluate(rows+late)
        self.assertEqual(evaluate(rows)['weights'], result['weights'])
        self.assertEqual(result['late_net'], -4)
        self.assertEqual(result['late_stress'], -6)
        self.assertEqual(result['cash'], .8)
        self.assertIsNone(evaluate(rows)['late_net'])

    def test_concentration_and_order(self):
        rows = [row(), row(variant='taker-fixed-raw'), row(idea='runner', ex_best=40),
                row('SOL', 'runner', ex_best=35)]
        a = evaluate(rows)
        self.assertEqual(a, evaluate(reversed(rows)))
        self.assertEqual(len(a['weights']), 2)
        self.assertEqual(a['cash'], .6)

    def test_safety(self):
        for bad in [row(n=20), row(dd=100), row(ex_best=-1), row(pf=None), row(window='late')]:
            self.assertEqual(evaluate([bad])['cash'], 1)
        result = evaluate([row(), row(window='late')])
        self.assertFalse(result['live'])
        decision = next(iter(result['decisions'].values()))
        self.assertTrue(decision['watch_only'])
        self.assertFalse(decision['live'])
        self.assertIn('simulated_fill', decision['blockers'])
        json.dumps(result, allow_nan=False)

    def test_invalid(self):
        for bad in [[row(), row()], [row(stress=float('nan'))], [row(days=43)]]:
            with self.assertRaises(ValueError):
                evaluate(bad)
