import copy
import unittest

from btc_dca_add_approval import FEATURES, TEST_START, TRAIN_START, evaluate, fit, predict

HOUR = 3600000


def episode(start, value, incremental, feature=1.):
    add = dict(at=start+HOUR, decisionAt=start+HOUR,
               features={k:feature for k in FEATURES},starterMarketNotional=200.,starterMarkedNet=0.)
    arms = {}
    for key in ('single','pullback','winner'):
        included = key != 'single'
        net = incremental if included else 0.
        arms[key] = dict(add=add if included else None, starterNotional=200.,
                         addNotional=100. if included else 0.,starterNet=value, addNet=net,
                         marks=[[start, -1., 0.],[start+HOUR, value, net]])
    return dict(entryAt=start,exitAt=start+HOUR,side=1,arms=arms,fundingVerified=True)


class ApprovalTests(unittest.TestCase):
    def training(self):
        return [episode(TRAIN_START+i*4*HOUR,1.,2.*i-6.,i) for i in range(7)]

    def test_chronological_freeze_with_future_and_missing_outcomes(self):
        rows = self.training()
        extra = episode(TEST_START-2*HOUR, 1.,9999.)
        extra['exitAt'] = TEST_START
        no_funding = episode(TRAIN_START+100*HOUR,1.,9999.)
        no_funding['fundingVerified'] = False
        normal = fit(rows, 'pullback')
        augmented = fit(rows+[extra,no_funding], 'pullback')
        self.assertEqual(normal['coefficients'], augmented['coefficients'])
        self.assertEqual(augmented['excluded'],dict(unresolved=1,fundingUnverified=1,missingFeatures=0))
        with self.assertRaises(ValueError):
            fit(rows+[episode(TEST_START,1.,3.)], 'winner')

    def test_decisions_ignore_test_label_and_skip_missing_values(self):
        model = fit(self.training(), 'winner')
        row = episode(TEST_START,2.,-7.,6.)['arms']['winner']
        self.assertEqual(predict(model,row['add'])[1], 'approve')
        row['addNet'] = 9999.
        self.assertEqual(predict(model,row['add'])[1], 'approve')
        row['add']['features']['signedReturn1h'] = None
        self.assertEqual(predict(model,row['add']), (None,'missing_features'))
        self.assertEqual(predict(fit([], 'winner'),row['add']), (None,'insufficient_training'))

    def test_gated_drawdown_and_open_valuation(self):
        a,b = [episode(TEST_START+i*4*HOUR, 1., pnl, x)
               for i,(pnl,x) in enumerate([(14.,-10.),(-6.,20.)])]
        b['exitAt']=None
        arm = evaluate([a,b], 'winner', fit(self.training(),'winner'))
        self.assertEqual((arm['netUSDT'],arm['realizedUSDT'],arm['openUSDT']),(-4.,1.,-5.))
        self.assertEqual((arm['approved'],arm['declined'],arm['open']),(1,1,1))
        self.assertAlmostEqual(arm['maxDrawdownPct'],100*5/1001)
        self.assertEqual(arm['addNetUSDT'],-6.)
        bad = copy.deepcopy(a)
        bad['arms']['winner']['marks'][-1][-1] += 1
        with self.assertRaisesRegex(ValueError,'disagree'):
            evaluate([bad], 'winner')
