import unittest
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path
from collector import lock_code
from pipeline import Engine, START, SPLIT, MIN, PAIRS, change


def event(pair, t, i, ask=101, qty=100):
    return dict(arg=dict(channel='books', instId=pair), action='snapshot' if not i else 'update',
                data=[dict(ts=t-50, seqId=i, prevSeqId=i-1,
                           bids=[[100,100+i]],asks=[[ask,qty]])])


class Pipeline(unittest.TestCase):
    def run_grid(self, start=START, qty=100):
        rows = []
        engine = Engine(start+100,rows.append)
        for i in range(195):
            t = start+100+i*1000
            for p in PAIRS:
                engine.push(t,event(p,t,i,qty=qty))
        return rows

    def test_timing(self):
        row, = self.run_grid()
        self.assertEqual(row['minute'], START+2*MIN)
        self.assertEqual(row['algo_entry_ms'], START+2*MIN+100)
        self.assertEqual(row['exit_ms'], START+3*MIN+1100)
        self.assertAlmostEqual(row['btc_ofi'],60/144.75)
        self.assertLess(row['algo_stress'],row['algo_net'])

    def test_depth(self):
        self.assertEqual(self.run_grid(qty=1)[0]['reason'],'depth')

    def test_split(self):
        self.assertFalse(any(r['valid'] for r in self.run_grid(SPLIT-3*MIN)))

    def test_gap(self):
        engine = Engine(100,lambda _: None)
        engine.push(100,event(PAIRS[0],100,0))
        with self.assertRaises(ValueError):
            engine.push(200,event(PAIRS[0],200,2))

    def test_cross(self):
        with self.assertRaises(ValueError):
            Engine(100,None).push(100,event(PAIRS[0],100,0,99))

    def test_sign(self):
        self.assertEqual(change((1,2,3,4),(2,6,4,8)),10)
        self.assertEqual(change((1,2,3,4),(1,3,3,2)),3)

    def test_no_late_start(self):
        with TemporaryDirectory() as d, patch('collector.now',return_value=START):
            with self.assertRaises(FileNotFoundError):
                lock_code(Path(d),True)
