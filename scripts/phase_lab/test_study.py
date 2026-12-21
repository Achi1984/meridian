import unittest
from study import BAR, timeline, attribute, confirm, phase, screen, summarize


def candles():
    return [dict(time=i*BAR, volume=10, close=100+i%2) for i in range(110)]


class Tests(unittest.TestCase):
    def test_future(self):
        bars = candles()
        self.assertEqual(timeline(bars)[100*BAR],timeline(bars[:100])[100*BAR])
        self.assertNotIn(97*BAR,timeline(bars))

    def test_bad(self):
        for key,value in [('volume',0),('close',float('nan')),('time',0),('time',300*BAR)]:
            bars = candles()
            bars[50][key] = value
            with self.assertRaises(ValueError):
                timeline(bars)

    def test_cap(self):
        bars = candles()
        bars[-1]['volume'] = 4
        self.assertFalse(timeline(bars)[110*BAR]['liquid'])
        bars[-1]['volume'] = 10
        self.assertTrue(timeline(bars)[110*BAR]['liquid'])
        bars[-1]['close'] = 120
        self.assertFalse(timeline(bars)[110*BAR]['liquid'])

    def test_confirm(self):
        self.assertEqual(confirm('up','up','down'),'up')
        self.assertEqual(confirm('up','down','down'),'down')
        self.assertEqual(confirm('up','up',phase(-.04,0,0,0)),'crash')

    def test_coverage(self):
        trades = [dict(entry_time=i*BAR,signal_time=(i-1)*BAR,exit_time=i*BAR,
                       net=x,side=1) for i,x in enumerate([-5,3,-2],1)]
        data = attribute(dict(trades=trades),{2*BAR:dict(phase='up',liquid=True),
                                             3*BAR:dict(phase='down',liquid=True)})
        g = data['groups']
        self.assertEqual([g[k]['net'] for k in ('all','control','both','blocked')],[-4,1,3,-2])
        self.assertIn('incomplete_history',screen(data,data,'both')['blockers'])
        with self.assertRaises(ValueError):
            attribute(dict(trades=trades*2),{})

    def test_gate(self):
        data = dict(groups=dict(unknown=summarize([]),control=summarize([-1]),
                                both=summarize([2,-1]*60)))
        self.assertTrue(screen(data,data,'both')['blockers'])
        args = dict(reviewed=True,days=30,adjusted_p=.01,marked_dd=.099)
        self.assertFalse(screen(data,data,'both',**args)['blockers'])
        args['marked_dd'] = .10
        self.assertTrue(screen(data,data,'both',**args)['blockers'])
