import unittest
import numpy as np
import pandas as pd
from profiles100 import path,auc,split,fit,COMMON

class TestProfiles(unittest.TestCase):
    def test_thresholds(self):
        for a,b,expected in [(90,120,'down'),(110,110,'up'),(110,90,'reversal'),(91,109,'flat')]:
            self.assertEqual(path(np.array([100,a]+[b]*7199)),expected)

    def test_auc(self):
        self.assertEqual(auc([0,1],[1,1]),.5)
        self.assertEqual(auc([0,1],[1,2]),1)
        self.assertEqual(auc([0,1],[2,1]),0)
        self.assertTrue(np.isnan(auc([1,1],[2,1])))

    def test_purge(self):
        f=pd.DataFrame(dict(day=['2023-12-26','2023-12-27','2023-11-01','2024-05-01','2025-01-01'],
                            coin=['A','B','C','C','Z']))
        tr,te=split(f,2024)
        self.assertEqual(list(tr.coin),['A'])
        self.assertEqual(list(te.coin),['C'])

    def test_no_test_scaling(self):
        tr=pd.DataFrame({k:[1.,2.,3.] for k in COMMON}).assign(y=[0,1,1])
        te=tr.copy()
        p=fit(tr,te)
        te.loc[1,'rv']=1000
        te.y=0
        self.assertAlmostEqual(fit(tr,te)[0],p[0])
