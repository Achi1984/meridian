import csv
from math import prod
from statistics import median
import unittest
from audit import ROOT, effects, run


def rows(name):
    with (ROOT / (name+'.csv')).open() as f:
        return list(csv.DictReader(f))


def select(data, row, model=None):
    return [r for r in data if all(r[k]==row[k] for k in ('symbol','era','cost'))
            and r['model']==(model or row['model'])]


class Audit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        run()

    def test_interaction(self):
        self.assertEqual(effects(100,91,80,74),(-9,-20,3))
        data = rows('impact')
        self.assertEqual(len(data),8)
        for r in data:
            self.assertAlmostEqual(sum(float(r[k]) for k in ('base','delay','cost','interaction')),
                                   float(r['both']),places=5)

    def test_months(self):
        w = rows('../re6670/rolling')
        data = rows('months')
        self.assertEqual(len(data),384)
        for r in data:
            group = [v for v in select(w,r) if v['start'].endswith('-'+r['month'])]
            self.assertTrue(all(x['end']<y['start'] for x,y in zip(group,group[1:])))
            values = [float(v['vs_matched']) for v in group]
            self.assertEqual(len(values),int(r['n']))
            self.assertEqual(sum(v>0 for v in values),int(r['wins']))
            self.assertAlmostEqual(100*median(values),float(r['median_pp']),places=5)

    def test_omissions(self):
        y = rows('../re6670/annual')
        data = rows('omit')
        self.assertEqual(len(data),192)
        for r in data:
            def wealth(model):
                return 1000*prod(1+float(v['ret']) for v in select(y,r,model)
                                 if v['year']!=r['excluded'])
            self.assertAlmostEqual(wealth(r['model'])-wealth('matched'),float(r['gap_usd']),places=5)
