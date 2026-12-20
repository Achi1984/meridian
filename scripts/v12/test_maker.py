import unittest

from maker import run
from sweep import BAR
from test_sweep import setup

COST = dict(fee_bps=5,slip_bps=2,tick=.1,funding={})


def sample(n=19):
    bars = setup(n)
    bars[17].update(open=100.1, high=105)
    return bars


class MakerTest(unittest.TestCase):
    def test_orders_expire_cross_and_stop(self):
        for delta, reason in [({'low':100},'expired'),({'volume':0},'expired'),
                              ({'open':100},'post_only_cross'),({'open':99},'post_only_cross')]:
            bars = sample()
            bars[17].update(high=101)
            bars[17].update(delta)
            result = run(bars,COST)
            self.assertEqual(result['rejected'][reason],1)
            self.assertEqual(result['attempts'],result['missed']+result['rejected_fills'])
            self.assertEqual(result['fills'],0)
        self.assertEqual(run(sample(),dict(COST,stopped=True))['rejected']['stop'],1)

    def test_delay_and_friction(self):
        bars = sample()
        bars[16]['close'] = 100.07
        self.assertEqual(run(bars,COST)['open'],1)
        bars[-1]['high'] = 105
        trade, = run(bars,COST)['trades']
        self.assertEqual(trade['entry'],100)
        self.assertEqual(trade['exit_time'],19*BAR)
        fill = 104.2 * .9998
        self.assertAlmostEqual(trade['fees'],trade['size']*(100*.0002+fill*.0005))
        self.assertAlmostEqual(trade['net'],trade['size']*(fill-100)-trade['fees'])

    def test_fill_bar_stop_and_short(self):
        bars = sample()
        bars[17]['low'] = 97
        result = run(bars,COST)
        self.assertEqual(result['trades'][0]['reason'],'stop')
        self.assertAlmostEqual(result['equity'],995)
        bars[16].update(low=99,high=102,close=99.94)
        bars[17].update(open=99.9,high=101)
        bars[18]['low']=95
        trade, = run(bars,COST)['trades']
        self.assertEqual((trade['side'],trade['entry'],trade['reason']),(-1,100,'target'))

    def test_funding_and_filter(self):
        bars = sample(33)
        bars[-1]['high']=105
        with self.assertRaises(ValueError):
            run(bars,COST)
        trade, = run(bars,dict(COST,funding={32*BAR:.001}))['trades']
        self.assertAlmostEqual(trade['funding'],trade['size']*.1)
        bars=sample()
        bars[17].update(high=101)
        for b in bars[:16]:
            b['low']=99.9
        bars[16]['low']=99.85
        self.assertEqual(run(bars,COST)['attempts'],0)
