from unittest import TestCase
from external205 import BLOCK,DAY,END,START,STEP,account,decide,weekly_ex5
from history import LOCK


class Trend(TestCase):
    def test_sma_signal_no_future(self):
        bars={START-BLOCK-i*DAY:(1,1,1,2 if i<50 else 1) for i in range(200)}
        self.assertTrue(decide(bars,START,'sma50_200'))
        bars[START]=(0,0,0,float('nan'))
        self.assertTrue(decide(bars,START,'sma50_200'))

    def test_twelve_calendar_months_in_leap_year(self):
        mar2025=1740787200000
        bars={mar2025-BLOCK:(1,1,1,2),mar2025-BLOCK-365*DAY:(1,1,1,1)}
        self.assertTrue(decide(bars,mar2025,'momentum12'))
        mar2024=mar2025-365*DAY
        bars[mar2024-BLOCK-366*DAY]=(1,1,1,2)
        self.assertFalse(decide(bars,mar2024,'momentum12'))
        self.assertIsNone(decide(bars,mar2024+DAY,'momentum12'))

    def test_size_and_fees(self):
        bars={ts+DAY-BLOCK:(100,100,100,100) for ts in range(START,END,DAY)}
        result=account(bars,{START+STEP:100.,END-STEP:100.},'hold',14)
        self.assertAlmostEqual(result['net'],-2.8/1.0014)
        self.assertIsNone(result['closed_ex5'])
        self.assertTrue(result['forced_exit'])

    def test_week_removal(self):
        n,residual=weekly_ex5([(START+7*DAY*i,i-2) for i in range(6)])
        self.assertEqual((n,residual),(6,-2))

    def test_lock(self):
        with self.assertRaises(ValueError):
            decide({},LOCK,'hold')
