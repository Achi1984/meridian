import unittest
from datetime import date
from phases import direction,period,stats,DAY,CUT,END


class Phases(unittest.TestCase):
    def test_bounds_and_timestamp(self):
        for close,label in ((95,'negative'),(100,'zero'),(105,'positive')):
            opens={CUT-31*DAY:100,CUT-DAY:close,CUT:12345}
            self.assertEqual(direction(CUT,opens)[1],label)

    def test_outside_flat_and_calendar(self):
        with self.assertRaises(ValueError):
            direction(CUT,{CUT-31*DAY:100,CUT-DAY:105.001})
        with self.assertRaises(ValueError):
            direction(END-5*DAY,{})

    def test_split(self):
        self.assertEqual(period(CUT-6*DAY),'early')
        self.assertEqual(period(CUT-5*DAY),'crossing')
        self.assertEqual(period(CUT),'late')

    def test_weeks_not_trades(self):
        data=[(date(2024,1,1),10),(date(2024,1,7),-5),(date(2024,1,8),-2)]
        self.assertEqual(stats(data)['weeks'],2)
        self.assertEqual(stats(data)['ex5'],-2)
        self.assertIsNone(stats([])['top5_pct_positive'])

    def test_concentration(self):
        row=stats([(CUT+7*i*DAY,i+1) for i in range(6)])
        self.assertEqual(row['ex5'],1)
        self.assertAlmostEqual(row['top5_pct_positive'],100*20/21)
