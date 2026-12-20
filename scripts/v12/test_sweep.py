import unittest

from sweep import BAR, run

FREE = dict(fee_bps=0, slip_bps=0, funding=None)


def setup(n=18, signal=16):
    bars = [dict(time=i * BAR, open=100, high=101, low=99, close=100, volume=10)
            for i in range(n)]
    bars[signal]['low'] = 98
    return bars


class Sweep(unittest.TestCase):
    def test_next_open_only_and_two_r(self):
        bars = setup()
        bars[16]['high'] = 101
        self.assertEqual(run(bars[:17], 'LS01', FREE)['open'], 0)
        self.assertEqual(run(bars, 'LS01', FREE)['open'], 1)
        bars[17]['high'] = 105
        result = run(bars, 'LS01', FREE)
        trade, = result['trades']
        self.assertAlmostEqual(result['equity'], 1010)
        self.assertEqual(trade['entry_time'], 17*BAR)
        self.assertEqual(trade['regime'], 'unknown')
        self.assertLess(run(bars, 'LS01', dict(FREE, fee_bps=10, slip_bps=2))['equity'], 1010)
        self.assertFalse(run(bars, 'LS01', dict(FREE, stopped=True))['trades'])

    def test_bad_inputs(self):
        for bad in [dict(time=30*BAR), dict(closed=False), dict(confirm='0'),
                    dict(high=float('nan')), dict(low=110)]:
            bars = setup()
            bars[-1].update(bad)
            with self.assertRaises(ValueError):
                run(bars, 'LS01', FREE)

    def test_stop_first_and_gap_loss(self):
        bars = setup()
        bars[-1].update(high=106, low=95)
        self.assertAlmostEqual(run(bars, 'LS01', FREE)['equity'], 995)
        bars = setup(19)
        bars[-1].update(open=95, low=95)
        self.assertLess(run(bars, 'LS01', FREE)['equity'], 995)

    def test_ambiguity_and_short(self):
        bars = setup()
        bars[16]['high'] = 102
        bars[17]['low'] = 95
        self.assertFalse(run(bars, 'LS02', FREE)['trades'])
        bars[16]['low'] = 99
        self.assertFalse(run(bars, 'LS01', FREE)['trades'])
        self.assertAlmostEqual(run(bars, 'LS02', FREE)['equity'], 1010)

    def test_third_close_and_expiration(self):
        bars = setup(21)
        bars[16]['close'] = bars[17]['close'] = 99
        self.assertEqual(run(bars, 'LS01', FREE)['open'], 1)
        bars[18]['close'] = 99
        self.assertFalse(run(bars, 'LS01', FREE)['open'])

    def test_filters_and_regime(self):
        bars = setup(210, 208)
        bars[-1]['high'] = 105
        self.assertFalse(run(bars, 'LS03', FREE)['trades'])
        self.assertFalse(run(bars, 'LS04', FREE)['trades'])
        bars[208].update(close=101, volume=11)
        bars[112].update(close=99)
        for k in ('LS03', 'LS04'):
            self.assertEqual(run(bars, k, FREE)['trades'][0]['regime'], 'up')

    def test_funding_only_while_held(self):
        bars = setup(33)
        bars[-1]['high'] = 105
        with self.assertRaises(ValueError):
            run(bars, 'LS02', dict(FREE, funding={}))
        t, = run(bars, 'LS02', dict(FREE, funding={32*BAR: .001}))['trades']
        self.assertAlmostEqual(t['net'], 10 - t['size']*.1)
        bars[31]['high'] = 105
        self.assertAlmostEqual(run(bars, 'LS02', dict(FREE, funding={}))['equity'], 1010)

    def test_scaleout_and_votes(self):
        bars = setup(19)
        bars[17]['high'] = 103
        bars[18]['low'] = 97
        self.assertAlmostEqual(run(bars, 'LS05', FREE)['equity'], 1000)
        self.assertEqual(run(bars, 'LS06', FREE)['status'], 'unavailable')
        self.assertEqual(run(bars, 'LS06', FREE, {16*BAR:False})['equity'], 1000)
        self.assertAlmostEqual(run(bars, 'LS06', FREE, {16*BAR:True})['equity'], 995)
