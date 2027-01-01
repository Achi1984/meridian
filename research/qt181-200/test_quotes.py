import unittest
from quotes import pd,okx,top,walk,D


class Quotes(unittest.TestCase):
    def test_times(self):
        b=pd.read_csv('quotes_book.csv',parse_dates=['signal','scheduled'])
        self.assertEqual(len(b),16)
        self.assertTrue((b.scheduled>pd.to_datetime(b.event_time,unit='ms')).all())
        self.assertTrue((b.scheduled>pd.to_datetime(b.transaction_time,unit='ms')).all())
        self.assertTrue((b.best_bid_price<b.best_ask_price).all())

    def test_missing_depth(self):
        b=pd.read_csv('quotes_book.csv',parse_dates=['signal','scheduled'])
        a=top(b)
        self.assertEqual(a.covered.sum(),7)
        self.assertTrue(a.loc[~a.covered,'quote_net7'].isna().all())
        self.assertAlmostEqual(a.quote_net7.sum(),28.422991,places=5)

    def test_levels(self):
        self.assertEqual(walk([('1','4'),('2','3')],5,True),(D(60),2))
        with self.assertRaises(ValueError):
            walk([('1','4')],5,True)
        with self.assertRaises(ValueError):
            walk([('1','4'),('2','3')],5,False)

    def test_budget(self):
        for r in okx().itertuples():
            self.assertLessEqual(r.buy*(1+D(r.bp)/10000),1000)
            self.assertLess(r.net,0)
