import os
import unittest
from pathlib import Path
import pandas as pd
from liquidations240 import HERE, guard, run


class Sample(unittest.TestCase):
    def test_hashes_and_overlap(self):
        guard()
        sample = run(Path(os.environ['M18_LIQ']))
        pd.testing.assert_frame_equal(sample,pd.read_csv(HERE/'sample240.csv'),check_dtype=False)
        self.assertEqual(len(sample),57)
        self.assertEqual(sample.loc[~sample.valid_pair,'day'].tolist(),['2022-05-01','2024-07-01'])
        self.assertEqual(sample.filter(like='_signals').sum().sum(),0)
        valid = sample.loc[sample.valid_pair]
        self.assertEqual(valid.groupby('period').size().tolist(),[22,33])
        self.assertEqual(valid[['BTCUSDT','ETHUSDT']].sum().sum(),123749)

    def test_inventory(self):
        guard()
        ledger = pd.read_csv(HERE/'coverage240.csv')
        ids = {f'M19.{n}' for n in range(211,241)} | {f'RE{n}' for n in range(26,41)}
        self.assertEqual(len(ledger),45)
        self.assertEqual(set(ledger.id),ids)
        self.assertFalse(ledger.isna().any().any())
