import unittest
from history290 import pd,Path,coins
from gaps import gaps
class Signals(unittest.TestCase):
    def test_calendar(self):
        d=pd.read_csv('short.csv',parse_dates=['start'])
        self.assertTrue(d.start.dt.month.le(11).all())
        self.assertTrue((d.start.dt.minute%15==1).all())
        self.assertTrue(d.side.eq(-1).all())
        self.assertEqual(set(d.symbol),set(coins))
        self.assertTrue((d.selected==(d.residual>0)).all())
        self.assertTrue((d.groupby('symbol').start.diff().dropna()>=pd.Timedelta('120min')).all())
    def test_repair(self):
        pins=Path('pins.txt').read_text()
        self.assertNotIn('missing',pins)
        for s in ['XLM','XRP']:
            for m,n in [('02',3),('04',2)]:
                f=Path(f'cache/{s}USDT-1m-2022-{m}.zip')
                dates=gaps(f)
                self.assertEqual(len(dates),n)
                for day in dates:
                    self.assertIn(f'{s}USDT-1m-{day}.zip',pins)
