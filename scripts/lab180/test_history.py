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
        switched=[(i*h.src.HOUR,4,0.) for i in range(4,24,4)]
        load(bars,rates[:1]+switched)
        with self.assertRaisesRegex(ValueError,'ambiguous funding'):
            load(bars,rates[:1]+switched[1:])
        for old in (1,2,4):
            with self.assertRaisesRegex(ValueError,'ambiguous funding'):
                load(bars,[(0,old,0.)]+rates[1:])
        for b,r in [(bars[:-1],rates),(bars[1:],rates),(bars,rates[:-1]),
                    (bars,rates+rates[:1]),(bars,rates[::2])]:
            self.assertRaises(ValueError,load,b,r)

    def test_book_reasons_and_midnight(self):
        task=('BTCUSDT','bookDepth',0)
        failure=('bookDepth',{}, {}, {'url':'error'})
        raw={(h.DAY-1000,s):(1,100) for s in (-1,1)}
        with patch.object(h.depth,'part',side_effect=[failure,('bookDepth',raw,{}, {})]):
            _,data,_,errors,reasons=h.daily(task)
        self.assertFalse(errors)
        self.assertEqual(reasons[h.DAY],'sparse')
        self.assertNotIn(0,reasons)
        rows,_=h.features({},data,{},h.DAY-h.BAR,h.DAY+h.BAR)
        self.assertEqual(h.diagnostics(rows,reasons,h.DAY-h.BAR,h.DAY+h.BAR)['book_missing'],
                         {'no_pair':1,'sparse':1})
        with patch.object(h.depth,'part',return_value=failure):
            self.assertEqual(list(h.daily(task)[4].values()),['file_error']*96)

    def test_load_prior_day(self):
        # A valid pair in the final bucket of the pre-roll day belongs to FIRST.
        def fake(task):
            _,kind,day=task
            if kind=='bookDepth' and day==h.FIRST-h.DAY:
                data={(h.FIRST-i*1000,s):(i,100*i) for i in range(1,11) for s in (-1,1)}
                return kind,data,{},{}
            if kind=='bookDepth' and day==h.END-120*h.DAY:
                return kind,{},{},{'failed':'error'}
            return kind,{},{},{}
        with patch.object(h,'validate',return_value=([],{},{},{})), \
                patch.object(h,'monthly',return_value=None),patch.object(h.depth,'part',side_effect=fake):
            _,_,rows,e=h.load('BTC')
        self.assertEqual(rows[h.FIRST]['bid_share'],.5)
        self.assertEqual(e['coverage']['bid_share'],1)
        for n in (90,180,365):
            missing=e['windows'][str(n)]['book_missing']
            self.assertEqual(missing.get('file_error',0),96 if n>=180 else 0)
            self.assertEqual(sum(missing.values()),96*n-int(n==365))

    def test_monthly(self):
        t=h.START
        candle=[str(t),'100','101','99','100','10',str(t+h.BAR-1),'0','1','7']
        with patch.object(h.src,'rows',side_effect=[[candle],[[t+1,8,.01]]]):
            bars,buys,rates,_=h.monthly(('BTCUSDT',h.month(t)))
        self.assertEqual(buys,{t:.7})
        self.assertEqual(rates,[(t,8,.01)])
        self.assertEqual(bars[0]['time'],t)
