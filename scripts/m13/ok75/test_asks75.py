"""Synthetic L2 playback checks, no HTTP."""
import io
import unittest
from asks75 import jobs,replay,CUTOFF

def snapshot(ts):
    return 'snapshot',dict(ts=ts,bids=[['100','2','1']],asks=[['101','3','2'],['102','4','1']])

class TestBook(unittest.TestCase):
    def test_midnight(self):
        src=io.StringIO('venue,coin,day,minute\nOKX,JTOUSDT,2024-01-15,7200\n')
        self.assertEqual(jobs(src)[0][0],('JTOUSDT','2024-01-19'))

    def test_strict_order(self):
        data=[snapshot(500),('update',dict(ts=520,asks=[[101,0]])),('update',dict(ts=520,asks=[[102,7]]))]
        result=replay(data,[500,520,521,300521])
        self.assertEqual(result[500][-1],'no_book')
        self.assertEqual(result[520],(500,100,101,3,''))
        self.assertEqual(result[521],(520,100,102,7,''))
        self.assertEqual(result[300521][-1],'stale')

    def test_reset(self):
        data=[snapshot(500),('update',dict(ts=560,bids=[[105,10]])),snapshot(580)]
        result=replay(data,[570,581])
        self.assertEqual(result[570][-1],'crossed')
        self.assertEqual(result[581],(580,100,101,3,''))

    def test_bad_history(self):
        with self.assertRaises(ValueError): replay([snapshot(500),snapshot(499)],[560])
        with self.assertRaises(ValueError): replay([snapshot(CUTOFF)],[CUTOFF+1])
        with self.assertRaises(ValueError):
            jobs(io.StringIO('venue,coin,day,minute\nOKX,AAAUSDT,2026-11-30,1440\n'))

class RetryCSV(unittest.TestCase):
    def test_roundtrip(self):
        import csv
        from retry75 import write_groups
        from asks75 import FIELDS
        f=io.StringIO()
        a=['ABCUSDT','2024-01-15','123','','','','','','missing, archive']
        b=['XYZUSDT','2024-01-16','456','1705400160000','1','2','3','digest','']
        write_groups(f,[[a],[b]])
        self.assertEqual(list(csv.reader(io.StringIO(f.getvalue()))),[FIELDS,a,b])
