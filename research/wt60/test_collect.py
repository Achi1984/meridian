import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import collect as c


class TestCollect(unittest.TestCase):
    def test_seconds_and_side(self):
        t = c.START * 1000 + 1_999_999
        row = dict(symbol='SOLUSDT', exchange='binance-futures', price=101, amount=3,
                   timestamp=t, local_timestamp=t+10, side='buy')
        late = dict(row, local_timestamp=t+1000*c.BAR)
        self.assertEqual(c._events([row,dict(row, side='sell'),late],'SOLUSDT',c.START),
                         {0:[(t//10**6,1),(t//10**6,-1)]})
        with self.assertRaises(ValueError):
            c._events([row], 'DOTUSDT', c.START)
        with self.assertRaises(ValueError):
            c._events([], 'SOLUSDT', c.START)

    def test_partial_transfer(self):
        def market(s):
            if s=='ALGO':
                raise ValueError('bad grid')
            return [], {}, set(), {}
        def sample(task):
            s, day = task
            return s, {}, s+str(day), 'digest', None
        with TemporaryDirectory() as root, patch.object(c.f, '_market', market), \
                patch.object(c, '_sample', sample):
            dest = Path(root)/'sample.json'
            data, rates, gaps, oi, events = c.get(manifest=dest)
            self.assertNotIn('ALGO', data)
            self.assertEqual(set(data), set(c.COINS)-{'ALGO'})
            info = json.loads(dest.read_text())
            self.assertEqual(info['sampled_days']['WLD'],12)
            self.assertEqual(info['failures'],{'ALGO':'bad grid'})
            self.assertEqual(events['SOL'],{})
