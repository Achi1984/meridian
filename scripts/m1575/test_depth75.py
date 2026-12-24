import unittest

import numpy as np
import pandas as pd

from depth75 import classify


def frame(days, depths):
    return pd.DataFrame(dict(coin=list(range(len(days))), age=30,
                             day=[f"2025-03-{d:02d}" for d in days],
                             depth=depths))


class Liquidity(unittest.TestCase):
    def test_strict_dates_and_tie(self):
        x = frame([3,1,1,1,1,2,3], [3,1,2,3,4,5,2])
        x.index = [4,3,3,0,1,2,1]
        before = x.copy()
        y = classify(x)
        pd.testing.assert_frame_equal(x, before)
        self.assertListEqual(y.prior_n.tolist(), [5,0,0,0,0,4,5])
        self.assertListEqual(y.bucket.tolist(), ["deep"] + ["unknown"]*5 + ["thin"])
        self.assertEqual(y.median_prior.iloc[0], 3)
        self.assertEqual(y.median_prior.iloc[-1], 3)
        self.assertTrue(np.isnan(y.median_prior.iloc[-2]))

    def test_invalid_depths_excluded(self):
        x = frame([1]*5+[2]*5+[3], [1,2,3,4,5,0,-1,None,np.inf,"bad",1])
        y = classify(x)
        self.assertEqual(y.prior_n.iloc[-1], 5)
        self.assertListEqual(y.bucket.tolist(), ["unknown"]*10+["thin"])

    def test_future_and_same_day_values_cannot_change_bucket(self):
        x = frame([1]*6+[2,2,3], [1,2,3,4,5,6,3.5,2,2])
        y = classify(x)
        x.loc[7:, "depth"] = 1e6
        self.assertEqual(y.bucket.iloc[6], "deep")
        pd.testing.assert_series_equal(y.iloc[6], classify(x).iloc[6])

    def test_cutoff(self):
        x = frame([1], [1])
        x.loc[0,"day"] = "2026-12-01"
        with self.assertRaises(ValueError):
            classify(x)
