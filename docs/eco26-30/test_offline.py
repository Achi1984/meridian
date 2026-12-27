import json,tempfile,unittest
from pathlib import Path
from recorder27 import DAY,SYMBOLS,fixture,record,restore,decode
from controls28 import assess,D
class Offline(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.p=Path(d.name)/'fixture'
        self.f=fixture(SYMBOLS[0])
    def test_roundtrip(self):
        for s in SYMBOLS:
            p=self.p.with_name(s)
            self.assertEqual(restore(p,record(p,fixture(s)))[-1],(100,101,4,5))
    def test_append_forbidden(self):
        record(self.p,self.f)
        with self.assertRaises(FileExistsError):record(self.p,self.f)
    def test_corruption(self):
        r=record(self.p,self.f)
        data=self.p.read_bytes()
        for bad in [data.replace(b'ALGO',b'WLD'),data.splitlines(True)[0],data+data]:
            self.p.write_bytes(bad)
            with self.assertRaises(ValueError):restore(self.p,r)
    def test_cutoff(self):
        self.f[-1]['received']=1798758000000
        with self.assertRaises(ValueError):record(self.p,self.f)
        self.assertFalse(self.p.exists())
    def test_gap(self):
        for delta in [dict(prevSeqId=13),dict(seqId=9),dict(asks=[['99','2','0','1']])]:
            f=fixture(SYMBOLS[1])
            msg=json.loads(f[1]['raw'])
            msg['data'][0].update(delta)
            f[1]['raw']=json.dumps(msg)
            with self.assertRaises(ValueError):decode(f)
    def calc(self,qty='3',side='buy',arrival=1350,lot='1'):
        f=self.f
        f.append(dict(f[-1],received=DAY+1410,raw=f[-1]['raw'].replace('946684801300','946684801400').replace('"prevSeqId":15','"prevSeqId":19').replace('"seqId":19','"seqId":20')))
        return assess(f,DAY+1150,DAY+arrival,side,D(qty),D(lot),D('2'),D('1'),D('7'))
    def test_impact_not_twice(self):
        r=self.calc()
        self.assertEqual(r['synthetic_shortfall'],D('5.4256'))
        self.assertIsNone(r['actual_cost'])
    def test_sell(self):
        self.assertEqual(self.calc('4','sell')['synthetic_shortfall'],D('8.5572'))
    def test_unfilled(self):
        self.assertIsNone(self.calc('6')['full_vwap'])
    def test_tied(self):
        with self.assertRaises(ValueError):self.calc(arrival=1300)
    def test_minimum_lot(self):
        with self.assertRaises(ValueError):self.calc(lot='2')
