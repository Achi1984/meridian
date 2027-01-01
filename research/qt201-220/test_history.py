import unittest
from history import read, calendar, momentum, algo


class Checks(unittest.TestCase):
    def test_calendar(self):
        d=read('history_calendar.csv')
        g=calendar(d).query('era=="late" and lag==1 and cost=="base"').iloc[0]
        self.assertEqual((g.ahead,g.n,g.best_year),(3,5,2024))
        self.assertAlmostEqual(g.mean_delta_ex_best,-7.795094)
        d.loc[0,'start']=d.loc[1,'start']
        with self.assertRaises(ValueError):
            calendar(d)

    def test_weeks(self):
        d=read('../qt81-100/weekly.csv')
        c=read('../qt81-100/momentum.csv')
        rows=momentum(d,c)
        self.assertTrue((rows.without_top5<1000).all())
        with self.assertRaises(ValueError):
            momentum(d.iloc[1:],c)

    def test_reconciliation(self):
        d=read('../qt81-100/weekly.csv')
        c=read('../qt81-100/momentum.csv')
        c.loc[0,'end_usd']+=1
        with self.assertRaises(AssertionError):
            momentum(d,c)

    def test_years(self):
        d=read('history_algo.csv')
        g=algo(d)
        self.assertEqual(g.positive_ex_month.sum(),0)
        self.assertEqual(g.positive.tolist(),[1,1])
        with self.assertRaises(ValueError):
            algo(d.iloc[:-1])
