import csv
import gzip
import unittest
from collections import defaultdict


class Controls(unittest.TestCase):
    def test_paired(self):
        groups=defaultdict(dict)
        raw={}
        with gzip.open('daily.csv.gz','rt') as f:
            for x in csv.DictReader(f):
                raw[x['era'],x['cost'],x['lag'],x['date']]=float(x['RE81'])
        with open('passive.csv') as f:
            for r in csv.DictReader(f):
                groups[r['era'],r['cost'],r['lag']][r['model']]=r
        self.assertEqual(len(groups),8)
        for k,g in groups.items():
            self.assertEqual(len(g),5)
            self.assertEqual(len({(v['start'],v['end']) for v in g.values()}),1)
            r=g['RE81_full']
            fee={'base':.001,'stress':.0025}[k[1]]
            full=1000*raw[k+(r['end'],)]/raw[k+(r['start'],)]*(1-fee)/(1+fee)
            for m,amount in [('RE81_full',full),('RE81_half',500+full/2),('cash',1000)]:
                self.assertAlmostEqual(float(g[m]['end_usd']),amount,7)
        for model,wins,lower in [('RE81',8,7),('RE81_full',0,8),('RE81_half',4,8)]:
            self.assertEqual(sum(float(g['RE134']['cagr_pct'])>float(g[model]['cagr_pct']) for g in groups.values()),wins)
            self.assertEqual(sum(float(g['RE134']['dd_pct'])<float(g[model]['dd_pct']) for g in groups.values()),lower)
