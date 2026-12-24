"""Offline checks for exchange event timing and book quality."""
import unittest
from io import StringIO
from books80 import CUTOFF,jobs,replay,url

def snapshot(t,ask=10):
    return 'snapshot',dict(ts=t,asks=[[ask+j,1+j] for j in reversed(range(25))],bids=[[9,2]])

class TestL2(unittest.TestCase):
    def test_midnight(self):
        src=StringIO('venue,coin,day,minute\nOKX,JTOUSDT,2024-01-15,7200\n')
        items=jobs(src)
        self.assertEqual([(k[1],[r[4] for r in v]) for k,v in items],
                         [('2024-01-19',[0]),('2024-01-20',[250,1000,5000])])

    def test_pro(self):
        self.assertIn('/orderbook/pro/',url('DOSUSDT','2026-08-19'))
        self.assertIn('/orderbook/L2/',url('JTOUSDT','2024-01-19'))

    def test_levels(self):
        data=[snapshot(500),('update',dict(ts=510,asks=[[10,0],[11,7]]))]
        out=replay(data,[500,510,511])
        self.assertEqual(out[500]['error'],'no_book')
        self.assertEqual(len(out[510]['asks']),20)
        self.assertEqual(out[510]['asks'][0],[10,1])
        self.assertEqual(out[510]['asks'][-1],[29,20])
        self.assertEqual(out[511]['asks'][0],[11,7])

    def test_invalid(self):
        for stream in [[snapshot(500),snapshot(499)],[snapshot(500,0)],
                       [snapshot(CUTOFF)],[snapshot(500),('update',dict(ts=510,bids=[[8,-1]]))]]:
            with self.assertRaises(ValueError): replay(stream,[CUTOFF-1])
        self.assertRaises(ValueError,url,'ABCUSDT','2026-12-01')
        self.assertRaises(ValueError,jobs,StringIO('venue,coin,day,minute\nOKX,JTOUSDT,2026-11-30,1440\n'))

    def test_crossed_and_stale(self):
        out=replay([snapshot(700,9),snapshot(800)],[701,801,300801])
        self.assertEqual(out[701]['error'],'crossed')
        self.assertEqual(out[801]['error'],'')
        self.assertEqual(out[300801]['error'],'stale')
