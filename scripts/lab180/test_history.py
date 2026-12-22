import unittest
from unittest.mock import patch
import history as h


class HistoryTests(unittest.TestCase):
    def test_calendar(self):
        dates=sorted({h.month(t) for t in range(h.START,h.END,h.DAY)})
        self.assertEqual((dates[0],dates[-1],len(dates)),('2025-11','2026-11',13))
        self.assertEqual(h.END-h.START,373*h.DAY)
        self.assertEqual(h.END-h.FIRST,365*h.DAY)

    def test_no_future_or_zero_substitute(self):
        t=h.FIRST
        oi={t-h.depth.STEP-h.BAR:100,t-h.depth.STEP:110,t:200}
        rows,coverage=h.features({t-h.BAR:.45,t:.55},{t:.34},oi,t,t+2*h.BAR)
        self.assertAlmostEqual(rows[t]['oi_change'],.1)
        self.assertEqual(rows[t]['buy_share'],.45)
        self.assertEqual(rows[t]['bid_share'],.34)
        self.assertIsNone(rows[t+h.BAR]['oi_change'])
        self.assertIsNone(rows[t+h.BAR]['bid_share'])
        self.assertEqual(coverage,dict(complete=1,oi_change=1,bid_share=1,buy_share=2))

    def test_price_funding_holes(self):
        bars=[dict(time=i*h.BAR) for i in range(96)]
        fractions={b['time']:.6 for b in bars}
        rates=[(i*h.src.HOUR,8,0.) for i in (0,8,16)]
        def load(b,r):
            return h.validate([(b,fractions,r,{})],0,h.DAY)
        self.assertEqual(len(load(bars,rates)[2]),3)
        for b,r in [(bars[:-1],rates),(bars[1:],rates),(bars,rates[:-1]),
                    (bars,rates+rates[:1]),(bars,rates[::2])]:
            self.assertRaises(ValueError,load,b,r)

    def test_monthly(self):
        t=h.START
        candle=[str(t),'100','101','99','100','10',str(t+h.BAR-1),'0','1','7']
        with patch.object(h.src,'rows',side_effect=[[candle],[[t+1,8,.01]]]):
            bars,buys,rates,_=h.monthly(('BTCUSDT',h.month(t)))
        self.assertEqual(buys,{t:.7})
        self.assertEqual(rates,[(t,8,.01)])
        self.assertEqual(bars[0]['time'],t)
