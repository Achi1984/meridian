"""Artificial validation data only. No account or real observations."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import pandas as pd
import validate60 as v


class Validation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = tempfile.TemporaryDirectory()
        cls.folder = Path(cls.root.name)
        cls.source = cls.folder / 'example.csv'
        t = np.arange(v.START, v.END, v.MINUTE)
        rng = np.random.default_rng(772)
        x, y = rng.normal(size=(2, len(t)))
        d = pd.DataFrame(dict(minute=t, algo_ofi=x, btc_ofi=y,
                              algo_net=-.002+.003*x+.002*y, btc_net=-.002+.004*y,
                              exit_ms=t+60_090, valid=1))
        d.to_csv(cls.source, index=False)
        cls.frame = v.load(cls.source)
        cls.manifest = v.freeze(cls.frame)

    @classmethod
    def tearDownClass(cls):
        cls.root.cleanup()

    def test_calendar(self):
        self.assertEqual(v.day_name(v.CUT), '2027-02-02')
        self.assertEqual(v.day_name(v.END), '2027-04-03')
        table, masks = v.audit(self.frame)
        self.assertEqual(table.embargo.sum(), 2)
        self.assertFalse(masks['primary'].loc[v.CUT-v.MINUTE])
        self.assertEqual(table.lag_pairs.iloc[0], 0)
        self.assertTrue(table.sufficient.all())

    def test_no_early_access(self):
        with patch.object(v.time, 'time_ns', return_value=(v.CUT-1)*1_000_000):
            with self.assertRaises(ValueError):
                v.fit('absent', 'absent')
        with patch.object(v.time, 'time_ns', return_value=(v.END-1)*1_000_000):
            with self.assertRaises(ValueError):
                v.final('absent', 'absent', 'absent')

    def test_frozen(self):
        a = self.frame.copy()
        a.loc[v.CUT:, 'algo_net'] *= -2
        a.loc[v.CUT-v.MINUTE, 'algo_net'] = 1e6
        self.assertEqual(self.manifest, v.freeze(a))
        a.loc[v.START, 'algo_net'] = 42
        result, _ = v.evaluate(a, self.manifest)
        self.assertIn('training_sha256', result['reason'])

    def test_coverage(self):
        a = self.frame.copy()
        a.loc[a.index[:73], ['btc_ofi','algo_ofi','algo_net','btc_net','exit_ms']] = np.nan
        a.iloc[:73, a.columns.get_loc('reported')] = False
        result, _ = v.evaluate(a, self.manifest)
        self.assertEqual(result['reason'], 'coverage')
        self.assertNotIn('models', result)

    def test_malformed(self):
        t = v.START
        row = f'{t},0,0,0,0,{t+v.MINUTE},1'
        path = self.folder / 'bad.csv'
        for data in [row+'\n'+row, row.replace(',0,', ',inf,'),
                     f'{t},0,0,0,0,{t+12},1', f'{t+1},0,0,0,0,{t+v.MINUTE+1},1']:
            path.write_text(','.join(v.FIELDS)+'\n'+data+'\n')
            with self.assertRaises(ValueError):
                v.load(path)

    def test_shift_and_empty(self):
        path = self.folder / 'gap.csv'
        path.write_text(','.join(v.FIELDS)+'\n'+f'{v.START},1,2,3,4,{v.START+60000},1\n'
                        +f'{v.START+60000},,,,,,0\n')
        frame = v.load(path)
        self.assertEqual(frame.iloc[1440].btc_previous_day, 2)
        self.assertTrue(np.isnan(frame.iloc[1441].btc_previous_day))
        table, _ = v.audit(frame)
        self.assertEqual(table.iloc[0].invalid, 1)
        self.assertEqual(table.iloc[0].missing, 1438)

    def test_90_days(self):
        lock = self.folder / 'locked.json'
        output = self.folder / 'result'
        with patch.object(v.time, 'time_ns', return_value=v.CUT*1_000_000):
            v.fit(self.source, lock)
            with self.assertRaises(FileExistsError):
                v.fit(self.source, lock)
        with patch.object(v.time, 'time_ns', return_value=v.END*1_000_000):
            v.final(self.source, lock, output)
        result = json.loads((output/'result.json').read_text())
        model = result['models']['primary']
        self.assertGreater(model['ci95'][0], 0)
        self.assertEqual(model['test_n'], 86399)
        self.assertEqual(model['fit_n'], 43199)
        self.assertAlmostEqual(model['extended_mse'], 0)
        self.assertEqual(result['models']['lag24h']['fit_n'], 41759)
        self.assertAlmostEqual(result['models']['reverse']['delta_mse'], 0)

    def test_bootstrap(self):
        self.assertEqual(v.interval([1400]*60, [1400]*60), [1, 1])
        self.assertEqual(v.interval(range(60), [1400]*60), v.interval(range(60), [1400]*60))
        with self.assertRaises(ValueError):
            v.interval([1]*59, [1400]*59)
