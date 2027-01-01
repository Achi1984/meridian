import bz2
import gzip
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from compact import archive, encode, decode, MAX, replay


class Tests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.source = Path(tmp.name)/'stream.gz'
        self.target = self.source.with_suffix('.bz2')
        self.rows = b'[1, {"seqId": 2}]\n[1, {"size": "0.0100000"}]\n'
        self.source.write_bytes(gzip.compress(self.rows))

    def test_exact(self):
        meta = archive(self.source,self.target)
        self.assertEqual(meta['count'],2)
        with bz2.open(self.target,'rb') as src:
            self.assertEqual(b''.join(decode(src)),self.rows)
        self.assertEqual(gzip.decompress(self.source.read_bytes()),self.rows)

    def test_no_overwrite(self):
        self.target.write_bytes(b'old')
        with self.assertRaises(FileExistsError):
            archive(self.source,self.target)
        self.assertEqual(self.target.read_bytes(),b'old')

    def test_reject_broken_source(self):
        self.source.write_bytes(self.source.read_bytes()[:-2])
        with self.assertRaises(EOFError):
            archive(self.source,self.target)
        self.assertFalse(self.target.exists())

    def test_reordered_or_missing(self):
        stream = BytesIO()
        encode(BytesIO(self.rows),stream)
        a,b,c = stream.getvalue().splitlines(keepends=True)
        for data in (b+a+c,a+b,a+c,a+b+b+c,b''):
            with self.assertRaises(ValueError):
                list(decode(BytesIO(data)))

    def test_reject_truncated_archive(self):
        archive(self.source,self.target)
        with self.assertRaises(EOFError):
            self.read_truncated()

    def read_truncated(self):
        with bz2.open(BytesIO(self.target.read_bytes()[:-3]),'rb') as src:
            list(decode(src))

    def test_bad_rows(self):
        for bad in (b'',b'[2,{}]',b'[3,{}]\n[2,{}]\n',b'x'*(MAX+1),b'[true,{}]\n'):
            with self.assertRaises(ValueError):
                encode(BytesIO(bad),BytesIO())

    def test_engine_parity(self):
        import json
        from feed import PAIRS
        with gzip.open(self.source,'wt') as out:
            for i in range(195):
                t = 60000100+1000*i
                for p in PAIRS:
                    e = dict(arg=dict(channel='books',instId=p),
                             action='snapshot' if not i else 'update',
                             data=[dict(ts=t-50,seqId=i,prevSeqId=i-1,
                                        bids=[[100,100+i]],asks=[[101,100]])])
                    print(json.dumps([t,e]),file=out)
        archive(self.source,self.target)
        result = replay([self.target])
        self.assertEqual(result['valid'],1)
        self.assertEqual(result,replay([self.source]))

    def test_isolated_smoke(self):
        from compact import smoke
        from unittest.mock import patch
        from feed import PAIRS
        folder = self.target.parent/'isolated'
        e = dict(arg=dict(channel='trades',instId=PAIRS[0]),data=[])
        with patch('feed.messages',return_value=(r for r in [(101,e)])):
            self.assertEqual(smoke(folder)['events'],1)
        self.assertTrue((folder/'SMOKE').is_file())
        with self.assertRaises(FileExistsError):
            smoke(folder)
