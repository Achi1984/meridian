import unittest
from unittest.mock import patch
import compare as c


class Comparison(unittest.TestCase):
    def test_calendar(self):
        end=c.history.END
        older=c.year_loader(end-365*c.DAY)
        recent=c.year_loader(end)
        self.assertEqual(older.END,recent.FIRST)
        self.assertEqual(older.FIRST,c.src.stamp(12)-730*c.DAY)
        self.assertEqual(c.history.END,end)

    def test_delayed(self):
        minutes={i*c.MIN:dict(time=i*c.MIN,open=101,close=101,low=101,high=101)
                 for i in range(15)}
        minutes[0]['low']=90
        minutes[c.MIN]['low']=99
        bars=[c.aggregate(list(minutes.values()))]
        bars.extend(dict(time=i*c.BAR,open=101,close=101,low=101,high=101) for i in range(1,16))
        rates={0:.1,c.BAR:.001}
        result=c.delayed(minutes,bars,1,100,rates,1)
        self.assertEqual(result[1]['end'],15*c.BAR)
        self.assertAlmostEqual(result[1]['funding'],-.001*101*c.replay.NOTIONAL/100)
        self.assertEqual(c.delayed(minutes,bars,1,100,rates,5)[0],'miss')
        minutes[5*c.MIN]['open']=100
        self.assertEqual(c.delayed(minutes,bars,1,100,rates,5)[0],'cross')
        bars[0]['high']=102
        with self.assertRaises(ValueError):
            c.delayed(minutes,bars,1,100,rates,1)

    def test_group_and_scale(self):
        bars=[dict(time=i*c.BAR,open=100,close=100,high=101,low=99,volume=1) for i in range(113)]
        bars[96].update(close=103,high=103,volume=3)
        flow={97*c.BAR:dict(buy_share=.61,bid_share=.51,oi_change=.02)}
        for price,group in [(103,'equal'),(104,'cross'),(102,'fill')]:
            bars[97].update(open=price,high=105)
            rows=c.slots_for('SOL',bars,{},flow,{},97*c.BAR,113*c.BAR,False)
            self.assertEqual(rows[0]['group'],group)
            self.assertEqual(rows[0]['regime'],'up')
            self.assertEqual(c.report(rows,['SOL'],False)['taker_by_maker'][group]['fills'],1)
        self.assertAlmostEqual(c.stats(rows,'maker',20)['net'],.15*c.stats(rows,'maker',3)['net'])
        self.assertAlmostEqual(c.stats(rows,'maker',3)['net'],c.replay.summarize(rows,'maker')['net'])

    def test_missing_minute(self):
        with patch.object(c.depth,'archive',return_value=[]):
            with self.assertRaises(ValueError):
                c.minute_day(('BTC',0))
