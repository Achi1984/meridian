import csv
from pathlib import Path
import math
import unittest
from factors import DAY,measures,separation,summary,WINDOWS

T=WINDOWS['early'][0]
D=T//DAY


class FactorTests(unittest.TestCase):
    def test_prior_only(self):
        closes={D-21+i:100+i for i in range(21)}
        base=measures(closes,T)
        closes[D]=1e6
        closes[D+1]=1.
        self.assertEqual(base,measures(closes,T+DAY-1))
        self.assertEqual(base[1],1.)
        self.assertGreater(base[0],0)

    def test_signed(self):
        self.assertEqual(measures({D-i:100+i for i in range(1,22)},T)[1],-1.)
        self.assertEqual(measures({D-i:100+i%2 for i in range(1,22)},T)[1],0.)

    def test_annualization(self):
        closes={D-i:100 for i in range(1,22)}
        self.assertEqual(measures(closes,T),(0,None))
        closes[D-1]=110
        self.assertAlmostEqual(measures(closes,T)[0],10*math.sqrt(365/20))

    def test_missing(self):
        closes={D-i:1. for i in range(1,21)}
        self.assertEqual(measures(closes,T),(None,None))
        closes[D-21]=math.nan
        self.assertEqual(measures(closes,T),(None,None))

    def test_lock(self):
        for t in (WINDOWS['early'][1],WINDOWS['OKX'][1],0):
            with self.assertRaises(ValueError):
                measures({},t)

    def test_separation(self):
        self.assertIsNone(separation([],[1]))
        self.assertEqual(separation([2,1],[1]),.75)

    def test_grouping(self):
        values=list(summary([('early',2022,7,'long','win',(1,None,0))]))
        self.assertEqual(len(values),12)
        for row in values:
            self.assertEqual(row[5],int(row[3]=='vol_pct'))
            self.assertEqual(row[-1],'')

    def test_table(self):
        with Path(__file__).with_name('factors.csv').open() as f:
            rows=list(csv.DictReader(f))
        self.assertEqual(len(rows),126)
        for row in rows:
            self.assertEqual(int(row['total']),sum(int(row[k]) for k in ('wins','losses','missing')))
            if row['period'] in ('OKX','early') and row['sleeve']=='both':
                self.assertEqual(int(row['total']),249 if row['period']=='OKX' else 181)
