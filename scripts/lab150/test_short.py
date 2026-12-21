import unittest
from unittest.mock import patch
from short import BAR, HOUR, model, replay

T = 20808*24*HOUR


def fixture():
    # Declining 4h ranges, one bounce and bearish confirmation.
    history = {T+i*HOUR: (200-i,201-i,198-i,199-i) for i in range(-120,0)}
    history[T-2*HOUR] = (200,204,199,203)
    history[T-HOUR] = (203,204,196,197)
    history[T] = (197,198,195,196)
    history[T+HOUR] = (196,197,194,195)
    history[T+2*HOUR] = (210,211,209,210)
    bars = []
    for t,(o,h,l,c) in history.items():
        for i in range(4):
            bars.append(dict(time=t+i*BAR, open=o, high=h, low=l, close=c, volume=1))
    rates = {t: .001 for t in history}
    return bars,rates,history


class ShortReplayTest(unittest.TestCase):
    def test_exact_engine_and_gap_exit(self):
        bars,rates,hist = fixture()
        bot = model.cohort(T)['bots']['Short']
        for t in range(T,T+3*HOUR,HOUR):
            model.step(bot,hist,t,-1,rates[t])
        for mode,row in replay(bars,rates,T,T+3*HOUR).items():
            self.assertEqual((row['closed'],row['open'],row['signals']),(1,0,1))
            self.assertAlmostEqual(row['net'],bot[mode]['equity']-1000)
            self.assertAlmostEqual(row['dd'],100*bot[mode]['drawdown'])
            self.assertAlmostEqual(row['realized'],row['net'])
            trade=row['trades'][0]
            self.assertAlmostEqual(trade['exit_or_mark'],210*1.0003)
            q=trade['qty']
            self.assertAlmostEqual(row['funding'],q*.001*(196+210))
            self.assertAlmostEqual(row['slippage'],q*.0003*(197+210))
            self.assertAlmostEqual(row['net'],q*(197-210)-row['fees']-row['slippage']+row['funding'])
            self.assertAlmostEqual(row['stress'],q*(197*.9994*.999-210*1.0006*1.001)+row['funding'])

    def test_reserve_and_no_future_leak(self):
        bars,rates,_=fixture()
        r=replay(bars,rates,T,T+HOUR)
        x=r['compound']
        self.assertEqual((x['open'],x['closed'],x['realized'],x['funding']),(1,0,0,0))
        self.assertAlmostEqual(x['net'],x['trades'][0]['qty']-x['fees']-x['slippage'])
        bars[-1]['low']=-100
        rates[T+HOUR]=float('nan')
        self.assertEqual(r,replay(bars,rates,T,T+HOUR))

    def test_intrabar_stop_and_negative_funding(self):
        bars,rates,_=fixture()
        rates[T+HOUR] = -.003
        bars[-7]['high']=220
        r=replay(bars,rates,T,T+2*HOUR)['fixed']
        self.assertEqual(r['closed'],1)
        self.assertAlmostEqual(r['funding'],-.003*196*r['trades'][0]['qty'])

    def test_no_trade(self):
        bars,rates,_=fixture()
        with patch.object(model,'setup',return_value=(None,'test')):
            row=replay(bars,rates,T,T+HOUR)['compound']
        self.assertEqual((row['signals'],row['net'],row['stress']),(0,0,0))

    def test_bad_windows_and_missing_data(self):
        bars,rates,_=fixture()
        self.assertRaises(ValueError,replay,bars,rates,T+1,T+HOUR)
        self.assertRaises(ValueError,replay,bars[:-9],rates,T,T+HOUR)
        del rates[T]
        self.assertRaises(ValueError,replay,bars,rates,T,T+HOUR)
