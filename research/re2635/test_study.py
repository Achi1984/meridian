import unittest
from unittest.mock import patch
import pandas as pd
import numpy as np
import study as s


class Audit(unittest.TestCase):
    def test_limit(self):
        with patch.object(s,'START',pd.Timestamp('2027-01-01')),patch.object(s,'END',pd.Timestamp('2027-02-01')):
            with self.assertRaises(ValueError):
                s.load('BTC',[])

    def test_prefix(self):
        x = np.arange(600)
        bars = pd.DataFrame({k:100+np.sin(x/8)+n for k,n in zip('ohlc',[0,1,-1,.1])})
        full = s.signals(bars)
        self.assertGreater(full.HA.sum(),1)
        for end in (10,51,193,499):
            pd.testing.assert_frame_equal(full.iloc[:end],s.signals(bars.iloc[:end]))

    def test_execution(self):
        ts = pd.date_range('2023-01-01',periods=5,freq='15min')
        data = pd.DataFrame(dict(o=[30,10,40,20,90],c=[11]*5),index=ts)
        sig = pd.DataFrame(dict(HA=[True,False],exit=[False,True]),index=ts[[0,2]])
        eq,trades = s.account(data,sig,'HA',14,15)
        self.assertAlmostEqual(eq[-1],2000*(1-.0014)/(1+.0014))
        self.assertEqual(trades[0][:2],(ts[1],ts[3]))
        self.assertEqual(s.account(data.drop(ts[1]),sig,'HA',14,15)[1],[])

    def test_calendar(self):
        days = pd.to_datetime(['2022-12-31','2023-01-01','2023-01-02','2023-01-09',
                               '2023-01-16','2023-01-23','2023-01-30','2023-01-31'])
        self.assertEqual(s.stress([(None,d,p) for d,p in zip(days,[4,5,6,7,8,9,10,-11])]),(-2,-1))

    def test_all_ledgers(self):
        journal = pd.read_csv('trades.csv',parse_dates=['exit','entry'])
        self.assertLess(journal.exit.max(),pd.Timestamp('2027-01-01'))
        scores = pd.read_csv('scores.csv')
        self.assertEqual(len(scores),72)
        for r in scores.itertuples():
            j = journal.query('era==@r.era and model==@r.model and bp==@r.bp and delay==@r.delay')
            if r.coin!='Mix':
                j = j[j.coin==r.coin]
            pnl = j.pnl/(2 if r.coin=='Mix' else 1)
            weekly = pnl.groupby(j.exit.dt.to_period('W-SUN')).sum()
            self.assertEqual(len(j),r.n)
            self.assertAlmostEqual(pnl.sum(),r.net,5)
            for vec,score in [(weekly,r.no5weeks),(pnl,r.no5)]:
                self.assertAlmostEqual(vec.sum()-vec.clip(lower=0).nlargest(5).sum(),score,5)

    def test_catalog(self):
        df = pd.read_csv('catalog.csv')
        self.assertEqual(df.project.nunique(),187)
        self.assertEqual(df[df.category=='Live bot'].commit.nunique(),24)
