"""First-only timing, strict thresholds and forward isolation."""
from unittest import TestCase
from history import LOCK, M
from oi165 import classify, event, first, pressure, START, STEP


class FromFirst(TestCase):
    def setUp(self):
        self.t = START+12*STEP
        self.bars = [dict(time=self.t+i*STEP,volume=100 if i%4<2 else 50,close=101.)
                     for i in range(16)]
        self.table = dict(close=[100.]*32,volume=[100.]*32,buy=[55.]*32)
        self.table['close'][15] = 102
        self.table['close'][19] = 104
        self.oi = {self.t+25*M:'24',self.t+55*M:'21'}

    def example(self):
        return event('SOL',self.t,self.bars,15,100.,self.table,self.oi)

    def test_strict_volume_and_profit(self):
        self.assertEqual(first(self.bars[:4],100,15),60)
        self.bars[3]['close'] = 100
        self.assertEqual(first(self.bars,100,15),120)
        self.bars[7]['volume'] = 150
        self.assertEqual(first(self.bars,100,15),180)
        self.assertIsNone(first(self.bars,101,15))

    def test_no_second_attempt(self):
        self.table['buy'][14] = 45
        row = self.example()
        self.assertEqual(row['first'],60)
        self.assertFalse(row['strong'])
        self.assertIsNone(row['group'])
        self.assertIsNone(row['next60_pct'])

    def test_forward_not_in_admission(self):
        before = self.example()
        self.bars[7]['close'] = 202.
        self.table['buy'][16] = 0.
        after = self.example()
        self.assertEqual(after.pop('next60_pct'),100.)
        self.assertEqual(before.pop('next60_pct'),0.)
        self.assertEqual(before,after)
        self.assertEqual(after['group'],'down')

    def test_empty_volume(self):
        self.table['buy'][14:16] = [0,0]
        self.table['volume'][14:16] = [0,0]
        self.assertIsNone(pressure(self.table,16)[1])
        self.assertIsNone(self.example()['strong'])

    def test_oi_windows_and_lock(self):
        for x,label in [(24,'flat'),(25,'up'),(None,'missing')]:
            self.oi[self.t+55*M] = x
            self.assertEqual(self.example()['group'],label)
        with self.assertRaises(ValueError):
            classify({},LOCK)
