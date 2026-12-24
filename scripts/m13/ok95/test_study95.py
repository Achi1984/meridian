"""Reconcile the published historical experiment without fetching archives."""
import unittest
from pathlib import Path
import pandas as pd
import numpy as np
from gates95 import choose
from independent95.reference import choose as independent

class Results(unittest.TestCase):
    def test_reference(self):
        rows=[(0,'C','OKX',0,10,5),(1,'C','Binance',0,20,7),
              (2,'C','OKX',10,30,9),(3,'C','OKX',20,21,3)]
        self.assertEqual(independent(rows),{1,3})
        self.assertEqual(choose(rows),independent(rows))

    def test_ledger(self):
        ledger=pd.concat(pd.read_csv(p,dtype={'mode':str}) for p in sorted(Path('.').glob('detail*.csv')))
        self.assertEqual(len(ledger),158*12)
        self.assertFalse(ledger.duplicated(['mode','bp','coin','venue','day']).any())
        summary=pd.read_csv('results.csv')
        for r in summary.itertuples():
            g=ledger[(ledger['mode']==r.name)&(ledger.bp==r.bp)]
            self.assertEqual(len(g),158)
            self.assertTrue((g.loc[g.reason!='take','net']==0).all())
            self.assertAlmostEqual(g.net.sum(),r.net,places=6)
            self.assertAlmostEqual((g.net-g.reference).sum(),r.delta,places=6)
            w=g.groupby(pd.to_datetime(g.day).dt.to_period('W')).net.sum()
            self.assertAlmostEqual(w.sum()-w.clip(lower=0).nlargest(5).sum(),r.ex5,places=6)
            self.assertTrue(g.day.max()<='2026-11-25')

    def test_no_double_exposure(self):
        ledger=pd.concat(pd.read_csv(p,dtype={'mode':str}) for p in sorted(Path('.').glob('detail*.csv')))
        for bp in [10,20]:
            for mode in ['92','all']:
                g=ledger[(ledger.bp==bp)&(ledger['mode']==mode)&(ledger.reason=='take')]
                schedule=pd.concat(pd.read_csv(f'../ok70/{v}_both_{bp}.csv').assign(venue=v)
                                   for v in ['OKX','Binance'])
                a=g.merge(schedule,on=['day','coin','venue'],validate='one_to_one').sort_values('day')
                self.assertEqual(len(a),len(g))
                for _,b in a.groupby('coin'):
                    start=pd.to_datetime(b.day)
                    end=start+pd.to_timedelta(b.minutes,unit='m')
                    self.assertTrue((start.iloc[1:].values>=end.iloc[:-1].values).all())
