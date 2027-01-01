import unittest
from unittest.mock import patch
import extra as e


class TestCoverage(unittest.TestCase):
    def test_calendar(self):
        self.assertEqual(len(e.DATES),13)
        self.assertLess(e.index(e.DATES[0]),0)
        self.assertEqual(e.index(e.DATES[0]),e.f._index(e.DATES[0])+e.SHIFT)

    def test_last_bar(self):
        day = e.DATES[0]
        k = e.index(day)+95
        liquidations={k-e.SHIFT:[(s,1) for s in (1,2,3)]}
        def oi(task):
            i = k+(task[1]!=day)
            return 'SOL',{i-e.SHIFT:100-(i-k)},{},None
        bars = {k:(1,1,1,1,10,8), k+1:(1,1,1,1,10,2)}
        with patch.object(e.collect,'_sample',return_value=('SOL',liquidations,'url','sha',None)), \
             patch.object(e.f,'_daily',side_effect=oi), \
             patch.object(e,'_klines',return_value=(bars,{},None)):
            self.assertEqual(e._one(('SOL',day))[0][2:],[1,3,1,1,1,1,1,1])

    def test_absence(self):
        with patch.object(e.collect,'_sample',return_value=('SOL',{},'url',None,'missing')), \
             patch.object(e.f,'_daily',return_value=('SOL',{},{},('oi','missing'))):
            self.assertEqual(e._one(('SOL',e.DATES[0]))[0][2:],[0,None,None,0,None,None,None,None])

    def test_sha_checked_bars(self):
        day = e.DATES[0]
        def rows(url,files):
            self.assertTrue(url.endswith('/SOLUSDT-15m-2021-01-01.zip'))
            for t in range(day,day+e.DAY,e.BAR):
                yield [t,10,11,9,10,5,t+e.BAR-1,50,5,3]
        with patch.object(e.f,'rows',side_effect=rows):
            self.assertEqual(len(e._klines('SOL',day)[0]),96)
