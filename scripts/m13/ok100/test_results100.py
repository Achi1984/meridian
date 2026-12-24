import unittest
import pandas as pd
import numpy as np
from profiles100 import auc

class AuditTests(unittest.TestCase):
    def test_histories(self):
        panel=pd.concat(pd.read_csv(p) for p in ['panel0.csv','panel80.csv'])
        self.assertEqual(len(panel),158)
        self.assertFalse(panel.duplicated(['venue','coin','day']).any())
        self.assertTrue(panel.day.between('2021-12-01','2026-11-25').all())
        self.assertAlmostEqual(panel.net.sum(),pd.read_csv('paths.csv').net.sum(),6)
        self.assertTrue(((panel.label=='up')|(panel.label=='reversal')|(panel.label=='flat')|(panel.label=='down')).all())

    def test_scores(self):
        pred=pd.read_csv('predictions.csv')
        scores=pd.read_csv('scores.csv',dtype={'year':str})
        for r in scores.itertuples():
            g=pred[pred.target==r.target]
            if r.year!='pooled': g=g[g.day.str.startswith(r.year)]
            self.assertEqual(len(g),r.n)
            self.assertAlmostEqual(auc(g.y,g.score),r.auc,7)

    def test_changes(self):
        changes=pd.read_csv('changes.csv',dtype={'mode':str})
        results=pd.read_csv('results.csv')
        for r in results[results.name!='base'].itertuples():
            g=changes[(changes.bp==r.bp)&(changes['mode']==r.name)]
            ctrl=results[(results.name=='base')&(results.bp==r.bp)].iloc[0]
            self.assertAlmostEqual((g.net-g.reference).sum(),r.net-ctrl.net,6)
            self.assertEqual(r.n,ctrl.n-(g.reason!='take').sum())
        family=pd.read_csv('family.csv')
        self.assertEqual(len(family),136)
        self.assertTrue(np.all(family.holm136>=family.p))
