"""Synthetic source and boundary tests, no network requests."""
import gzip
from hashlib import sha256
from pathlib import Path
import tempfile
import unittest
import zipfile

from history import LOCK, M
from oi135 import count, observations

DAY0 = 1704067200000
T = DAY0+90*M


class Observations(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.folder = self.root/'m194ctx'
        self.folder.mkdir()

    def archive(self,rows):
        p = self.folder/'metrics-2024-01-01.zip'
        with zipfile.ZipFile(p,'w') as archive:
            text = 'create_time,symbol,sum_open_interest,sum_open_interest_value\n'
            for ts,v in rows:
                text += f'2024-01-01 {ts}:00,ALGOUSDT,{v},90000\n'
            archive.writestr('ALGOUSDT-metrics-2024-01-01.csv',text)
        p.with_suffix('.sha256').write_text(sha256(p.read_bytes()).hexdigest())
        return p

    def test_exact_oi_amount(self):
        self.archive([('00:25',101),('01:20',999),('01:25',98),('01:30',103)])
        self.assertEqual(observations([T],self.root)[T],(101.,98.,None))

    def test_missing_no_fill_or_hash_bypass(self):
        self.assertEqual(observations([T],self.root)[T],(None,None,None))
        p = self.archive([('00:25',50),('01:20',99)])
        self.assertEqual(observations([T],self.root)[T],(50.,None,None))
        p.with_suffix('.sha256').unlink()
        self.assertEqual(observations([T],self.root)[T],(None,None,None))
        p.with_suffix('.sha256').write_text('invalid')
        with self.assertRaises(ValueError):
            observations([T],self.root)

    def test_duplicate(self):
        self.archive([('00:25',0),('00:25',10)])
        with self.assertRaises(ValueError):
            observations([T],self.root)
        with self.assertRaises(ValueError):
            observations([T,T],self.root)

    def test_liquidation_observation_edges(self):
        p = self.folder/'2024-01-01.csv.gz'
        with gzip.open(p,'wt') as f:
            f.write('exchange,symbol,timestamp,local_timestamp,side\n')
            lo,hi = (T-60*M)*1000,T*1000
            for event,receipt,side in [(lo-1,lo,'buy'),(lo,lo+1,'buy'),(hi-4,hi-2,'sell'),
                                       (hi-3,hi,'buy'),(hi-2,hi-1,'buy'),(hi,hi+1,'buy')]:
                f.write(f'binance-futures,ALGOUSDT,{event},{receipt},{side}\n')
        self.assertEqual(observations([T],self.root)[T][-1],2)
        self.assertEqual(observations([T+120*M],self.root)[T+120*M][-1],0)
        (self.folder/'verify').mkdir()
        (self.folder/'verify/samples.csv').write_text('date,sha256\n2024-01-01,bad\n')
        with self.assertRaises(ValueError):
            observations([T],self.root)

    def test_midnight_and_missing_day(self):
        self.assertIsNone(count({'2024-01-01':[]},DAY0+15*M))
        self.assertEqual(count({'2023-12-31':[]},DAY0),0)
        self.assertEqual(count({'2023-12-31':[], '2024-01-01':[]},DAY0+15*M),0)

    def test_cutoff(self):
        with self.assertRaises(ValueError):
            observations([LOCK],self.root)
        with self.assertRaises(ValueError):
            count({},LOCK)
