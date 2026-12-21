import unittest
from unittest.mock import patch
from archive import DAY, BAR, START, END, combine, src, month, url, fetch


class ArchiveTest(unittest.TestCase):
    def test_calendar(self):
        dates=sorted({month(t) for t in range(START,END,DAY)})
        self.assertEqual(len(dates),13)
        self.assertEqual(month(START+BAR),month(START))
        self.assertTrue(url(dates[0],'15m').endswith('ALGOUSDT-15m-2025-11.zip'))
        self.assertEqual(url(dates[-1],'fundingRate'),src.source('ALGOUSDT',11,'fundingRate'))
        self.assertEqual(END-START,367*DAY)

    def test_normalize(self):
        candle=[str(START),'1','2','.9','1.5','22',str(START+BAR-1)]
        with patch.object(src,'rows',side_effect=[ [candle], [[START+13,8,'-.00002']] ]):
            bars,payments,_=fetch(month(START))
        self.assertEqual(bars[0]['time'],START)
        self.assertEqual(payments,[(START,8,-.00002)])

    def test_variable_grid_and_missing_data(self):
        bars=[dict(time=t) for t in range(START,START+DAY,BAR)]
        rates=[(START+i*src.HOUR,h,.0001) for i,h in ((0,8),(8,4),(12,4),(16,4),(20,4))]
        def run(b,r):
            return combine([(b,r,{})],START,START+DAY)
        self.assertEqual(run(bars,rates)[2]['intervals_hours'],{8:1,4:4})
        for b,r in [(bars[:-1],rates),(bars[1:],rates),(bars,rates[:-1]),
                    (bars,rates[1:]),(bars,rates[:2]+rates[3:]),(bars,rates+rates[:1])]:
            self.assertRaises(ValueError,run,b,r)
