import unittest
from check230 import flags,pd

class Check(unittest.TestCase):
    def test_strict(self):
        dates=pd.date_range('2021-01-01',periods=202)
        o=pd.Series([1.]*200+[2.,.5],index=dates)
        self.assertEqual(flags(o,dates[-1]+pd.Timedelta('1min')),(True,False))
        self.assertEqual(flags(o,dates[-1]+pd.Timedelta('2min')),(False,True))
        with self.assertRaises(ValueError):
            flags(o,dates[200]+pd.Timedelta('1min'))
        with self.assertRaises(ValueError):
            flags(o,dates[-1]+pd.Timedelta('2D'))

    def test_calendar(self):
        d=pd.read_csv('calendar.csv')
        self.assertEqual(len(d),767)
        self.assertFalse(d.duplicated(['symbol','start']).any())
        self.assertEqual((d.lag!=d.warm).sum(),8)
