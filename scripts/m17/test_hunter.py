import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from factory import build, export, summarize
from hunter import STEP, START, trade, triggers, validate, load


def bars():
    return [dict(openTime=START+i*STEP, open=100., close=100., quoteVolume=1., closed=True)
            for i in range(60)]


class Hunter(unittest.TestCase):
    def test_strict_volume_and_future(self):
        own, partner = bars(), bars()
        own[42].update(close=106, quoteVolume=2)
        self.assertNotIn('surge', triggers(own, partner, 42))
        own[42]['quoteVolume'] = 2.01
        self.assertIn('surge', triggers(own[:43], partner[:43], 42))
        own[43]['close'] = 1
        self.assertEqual(triggers(own, partner, 42), triggers(own[:43], partner[:43], 42))

    def test_stop_gap_and_cost(self):
        rows = bars()
        rows[43]['open'] = 110
        rows[45]['open'] = 90
        t = trade(rows, 42)
        self.assertEqual(t['entry_px'], 100)
        self.assertEqual(t['exit_px'], 90)
        self.assertAlmostEqual(t['net'], -.1019)
        self.assertAlmostEqual(t['stress'], -.1038)
        self.assertAlmostEqual(t['hold_net'], -.002)

    def test_gap(self):
        rows = load()['BTC-USDT']
        for field, value in [('closed',False), ('openTime',START), ('close',float('nan')),
                             ('quoteVolume',-1)]:
            with self.assertRaises(ValueError):
                validate([rows[0],dict(rows[1], **{field:value}),*rows[2:]])

    def test_no_signals(self):
        result = summarize(dict(trades=[], baseline=0, blocked=0))
        self.assertEqual(result['verdict'], 'reject')
        self.assertIsNone(result['mean_net'])

    def test_independent_totals(self):
        trials, candidates, ledger, gaps = build()
        self.assertEqual(len(ledger),1362)
        self.assertEqual([x['version'] for x in candidates], ['m17.07-v1-ETH-USDT-surge'])
        self.assertEqual([len(x) for x in gaps.values()], [1,1])
        self.assertAlmostEqual(candidates[0]['posthoc_stress_ex5_sum'], -.1327027, places=6)
        for t, n, net, stress in zip(trials,
                [170,97,168,137,87,275,119,134,45,130],
                [69.29834,-14.44073,-85.83340,-57.78730,7.71401,54.41248,60.71854,-56.00294,7.61079,-2.50534],
                [35.19494,-33.84569,-119.38111,-85.15689,-9.71113,-.69704,36.83394,-82.77371,-1.40584,-28.52886],
                strict=True):
            self.assertEqual(t['n'],n)
            self.assertAlmostEqual(t['mean_net']*n*100,net,delta=.000006)
            self.assertAlmostEqual(t['mean_stress']*n*100,stress,delta=.000006)
            rows = [r for r in ledger if r['version']==t['version']]
            self.assertTrue(all(a['exit']<=b['entry'] for a,b in zip(rows, rows[1:])))
            self.assertTrue(all(r['exit']<'2024' for r in rows))

    def test_no_overwrite(self):
        with TemporaryDirectory() as d:
            path = Path(d)/'archive'
            export(path)
            with self.assertRaises(FileExistsError):
                export(path)
