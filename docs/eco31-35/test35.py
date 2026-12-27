import unittest,gzip,json,tempfile
from pathlib import Path
from unittest.mock import patch
import analysis35 as a
from decimal import Decimal as D
class Test(unittest.TestCase):
    def test_no_reuse(self):
        levels={100:4,101:8}
        self.assertEqual(a.take(levels,True,3,10),(3000,1))
        self.assertEqual(a.take(levels,True,2,10),(2010,2))
    def test_bid(self):
        self.assertEqual(a.take({10:1,12:1},False,1,1),(12,1))
    def test_missing(self):
        with self.assertRaises(ValueError):a.take({1:1},True,2,1)
    def test_snapshot(self):
        with tempfile.TemporaryDirectory() as d,patch.object(a,'L',Path(d)):
            p=Path(d)/'q.gz'
            b=dict(instId='dummy',ts='11',action='snapshot',asks=[['2','1','1']],bids=[['1','1','1']])
            with gzip.open(p,'wt') as f:
                for r in (b,dict(b,ts='12',action='update',bids=[['1','2','1']]),dict(b,ts='14')):
                    f.write(json.dumps(r)+'\n')
            m=dict(file=p.name,lines=3,sha256=a.sha(p))
            self.assertEqual(a.reconstruct(m,'dummy',13)[1],[1,2,2,1,12])
            for t in (12,15):
                with self.assertRaises(ValueError):a.reconstruct(m,'dummy',t)
            with self.assertRaises(ValueError):a.reconstruct(m,'other',13)
            p.write_bytes(b'changed')
            with self.assertRaises(ValueError):a.reconstruct(m,'dummy',13)
