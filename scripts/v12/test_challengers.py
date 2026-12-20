import unittest
from challengers import observe, compare, falling, atr_buffers, DAY, BAR
from attribution import permits, research
from lab import COST, experiment
from maker import run
from test_sweep import setup


class Challengers(unittest.TestCase):
    def test_atr_prefix_and_gap(self):
        bars=setup()
        bars[15].update(open=120,high=121,low=119,close=120)
        buff=atr_buffers(bars,.1)
        self.assertNotIn(12*BAR,buff)
        self.assertEqual(buff[13*BAR],1.)
        self.assertAlmostEqual(buff[15*BAR],1.7)
        self.assertEqual(atr_buffers(bars[:16],.1),{k:v for k,v in buff.items() if k<16*BAR})

    def test_prior_only(self):
        bars=setup(100)
        bars[96]['close']=98
        mask={b['time']:True for b in bars}
        self.assertEqual([k for k,v in falling(bars,mask).items() if v],[96*BAR])
        mask[96*BAR]=False
        self.assertFalse(any(falling(bars,mask).values()))

    def test_zero_buffer_matches_baseline(self):
        for short in (True,False):
            bars=setup()
            if short:
                bars[16].update(high=102,low=99)
                bars[-1]['low']=90
            else:
                bars[-1]['high']=110
            costs=dict(COST,funding={})
            base=research(bars,costs)[1]
            trial=run(bars,costs,mask=permits(bars,costs),buffers={16*BAR:0})
            self.assertEqual(len(trial['trades']),1)
            self.assertAlmostEqual(trial['equity'],base['equity'])
            self.assertEqual(trial['trades'][0]['reason'],'target')
            self.assertLess(compare(bars,costs)['LS10']['trades'][0]['size'],base['trades'][0]['size'])

    def test_archive(self):
        bars=setup(96)
        src=dict(start=0,until=DAY,bars=bars,rates={0:0,32*BAR:0,64*BAR:0})
        start=observe({},src,'v1',COST,DAY)
        self.assertFalse(start['accounts'])
        previous=observe({},src,'v1',COST,0)
        self.assertEqual(len(previous['accounts']),4)
        self.assertEqual(observe(previous,src,'v1',COST,DAY),previous)
        with self.assertRaises(ValueError):
            observe(previous,src,'v2',COST,DAY)
        with self.assertRaises(ValueError):
            observe(previous,dict(src,bars=bars[1:]),'v1',COST,DAY)

    def test_new_rules_train_only(self):
        bars=setup(960)
        report,records=experiment(bars,{i*BAR:0 for i in range(0,960,32)},{},[])
        self.assertEqual(len(records),26)
        for key in records:
            if key.endswith(('LS08','LS09','LS10')):
                self.assertIn(key.split('-')[0],['train','train_stress'])
