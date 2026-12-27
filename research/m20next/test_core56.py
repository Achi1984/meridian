import unittest
from datetime import date
from tempfile import TemporaryDirectory
from pathlib import Path
from core56 import prior, compare, targets, DAY, WINDOWS


class CoreTest(unittest.TestCase):
    def setUp(self):
        start,end = WINDOWS['early']
        self.days = {start+i*DAY:dict(RE134=0,algo=0,**{'183':0}) for i in range((end-start).days+1)}
        self.fx = dict.fromkeys(self.days,1.0)
        self.fx[start-DAY] = 1.0

    def test_strict_prior(self):
        d = date(2022,2,1)
        self.assertEqual(prior({d-DAY:.25,d:.75},d),.25)
        with self.assertRaises(ValueError):
            prior({d-DAY*36:.5},d)
        with self.assertRaises(ValueError):
            prior({d:.25},date(2027,1,1))

    def test_no_targets_as_returns(self):
        del self.days[min(self.days)]['RE134']
        with self.assertRaises(ValueError):
            compare('early',7,self.days,self.fx)

    def test_fx(self):
        del self.fx[min(self.fx)]
        with self.assertRaises(ValueError):
            compare('early',7,self.days,self.fx)

    def test_extra_day_locked(self):
        self.days[date(2027,1,1)] = {}
        with self.assertRaises(ValueError):
            compare('early',7,self.days,self.fx)

    def test_pinned(self):
        with TemporaryDirectory() as path:
            Path(path,'2898.csv').write_text('first_open,RE134')
            with self.assertRaises(ValueError):
                targets(path)

    def test_combined_change(self):
        self.fx[max(self.fx)] = 1.1
        results = compare('early',14,self.days,self.fx)
        self.assertEqual(len(results),6)
        for monthly in (False,True):
            for model, weight in [('pair',0),('RE134',1),('RE134_60',.6)]:
                stats = results[model,monthly]
                self.assertAlmostEqual(stats['net'],1000*(1+.1*weight)*.9986/1.0014-1000)
                self.assertAlmostEqual(stats['ex5weeks'],-28000/10014)
                self.assertAlmostEqual(stats['dd'],28/10014)
