import unittest
from shorts import run, short, HOUR

T = 20808*24*HOUR


def fixture():
    # Declining range, bullish bounce, bearish confirmation, gap above stop.
    history = {T+i*HOUR: (200-i,201-i,198-i,199-i) for i in range(-112,0)}
    history[T-2*HOUR] = (200,204,199,203)
    history[T-HOUR] = (203,204,196,197)
    history[T] = (197,198,195,196)
    history[T+HOUR] = (196,197,194,195)
    history[T+2*HOUR] = (210,211,209,210)
    bars = [dict(time=t+i*short.BAR, open=o, high=h, low=l, close=c, volume=1)
            for t,(o,h,l,c) in history.items() for i in range(4)]
    return bars, {t:.001 for t in history}


class Short159Test(unittest.TestCase):
    def test_exact_v148_and_curve(self):
        bars,rates = fixture()
        ends = [T+i*HOUR for i in (1,2,3)]
        baseline = [short.replay(bars,rates,T,end) for end in ends]
        actual = run(bars,rates,T,ends[-1])
        for k,row in actual.items():
            for field in ('net','fees','stress','slippage','funding','closed','open','dd','realized'):
                self.assertEqual(row[field],baseline[-1][k][field])
            self.assertEqual(len(row['curve']),3)
            for value,ref in zip(row['curve'],baseline):
                self.assertAlmostEqual(value,ref[k]['net'])
            self.assertLess(row['net'],0)
            self.assertEqual(row['without3'],row['net'])

    def test_exclude_closed_winner_only(self):
        bars,rates = fixture()
        row = run(bars,rates,T,T+HOUR)['fixed']
        self.assertGreater(row['net'],0)
        self.assertEqual(row['without3'],row['net'])
        # Force a large funding credit into an otherwise losing close.
        rates[T+HOUR] = .10
        row = run(bars,rates,T,T+3*HOUR)['fixed']
        self.assertGreater(row['net'],0)
        self.assertEqual(row['top3'],[row['net']])
        self.assertEqual(row['without3'],0)

    def test_variable_cadence(self):
        bars,rates = fixture()
        sparse = {t:r for t,r in rates.items() if t>=T or t%(8*HOUR)==0}
        self.assertEqual(run(bars,sparse,T,T+3*HOUR),run(bars,rates,T,T+3*HOUR))
        del sparse[T-8*HOUR]
        self.assertRaises(ValueError,run,bars,sparse,T,T+3*HOUR)
        self.assertRaises(ValueError,run,bars[1:],rates,T,T+3*HOUR)
        self.assertRaises(ValueError,run,bars,rates,T+1,T+3*HOUR)
