import unittest
import pandas as pd
from depth import revisions, annual, algo


class Checks(unittest.TestCase):
    def test_revision(self):
        a=dict(asOf='2026-12-22T03:00',curve=[['2026-12-21',1],['2026-12-22',1]])
        b=dict(asOf='2026-12-23T03:00',curve=[['2026-12-21',.99],['2026-12-22',1.02]])
        self.assertEqual([x[-2:] for x in revisions(a,b)],[(-100.,False),(200.,True)])

    def test_year(self):
        d=pd.DataFrame(dict(era='early',lag=1,cost='base',date=pd.to_datetime(['2018-12-31','2019-01-02']),
                            RE81=[1200,900],RE134=[1000,950]))
        y=annual(d).iloc[-1]
        self.assertAlmostEqual(y.dd81,25)
        self.assertAlmostEqual(y.ret134,-5)

    def test_duplicate(self):
        legs=pd.read_csv('legs.csv')
        with self.assertRaises(ValueError):
            algo(pd.concat([legs,legs.iloc[:1]]),pd.read_csv('exits.csv'))

    def test_missing(self):
        legs=pd.read_csv('legs.csv')
        legs.loc[0,'minute_open']=float('nan')
        with self.assertRaises(ValueError):
            algo(legs,pd.read_csv('exits.csv'))

    def test_funding(self):
        d=algo(pd.read_csv('legs.csv'),pd.read_csv('exits.csv'))
        self.assertAlmostEqual(d.double_cost.nsmallest(6).sum(),.28797873757)
