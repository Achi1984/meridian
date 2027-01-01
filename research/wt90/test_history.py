import unittest
from unittest.mock import patch
import history as h


class HistoryTests(unittest.TestCase):
    def test_calendar(self):
        self.assertEqual(len(h.MONTHS[1:-1]),47)
        self.assertEqual(h.index(h.stamp(2022,1)),192)
        for t in (h.START,h.stamp(2024,2,29),h.END-h.BAR):
            self.assertEqual(h.f._index(t)+h.SHIFT,h.index(t))

    def test_bad_bar(self):
        t=h.START
        row=[t,100,102,99,101,10,t+h.BAR-1,1000,3,7]
        self.assertEqual(h._validate(row,t),(100,102,99,101,10,7))
        with self.assertRaises(ValueError):
            h._validate(row,t+h.BAR)
        row[5]=0
        with self.assertRaises(ValueError):
            h._validate(row,t)

    def test_warmup(self):
        def rows(url,files):
            self.assertIn('2021-12',url)
            for i in range(-96,192):
                t=h.START+i*h.BAR
                if 'fundingRate' in url:
                    if i%32==0:
                        yield [t,8,.0001]
                else:
                    yield [t,100,102,99,101,10,t+h.BAR-1,1000,3,7]
        with patch.object(h.f,'rows',side_effect=rows):
            _,bars,grid,rates,_=h._month(('ALGO',(2021,12),(2022,1)))
        self.assertEqual(len(bars),192)
        self.assertEqual(len(grid),6)
        self.assertEqual(min(rates),0)

    def test_flat_halt(self):
        t=h.START
        row=[t,100,100,100,100,0,t+h.BAR-1,0,0,0]
        self.assertEqual(h._validate(row,t),(100,100,100,100,0,0))
