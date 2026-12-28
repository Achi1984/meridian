import unittest,tempfile,sys
from pathlib import Path
from safe import create_pair,transact
T=1797979500000
def request(k,t):
    return dict(token=k,message='r'+k,action='reserve',ts=t,
                request=dict(token=k,account=k,coin='ALGO',event=t,side=1,lots=1,unit=100,loss=5,fee=1))
class Guard(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.a=Path(d.name)/'ledger'
        self.b=Path(d.name)/'witness'
        self.pin=create_pair(self.a,self.b,(1000,900,900,100,{'ALGO':'group'}),['a','b'])
        self.first=self.pin,self.a.read_bytes()
        self.send(request('a',T))
        self.send(dict(message='f',token='a',action='entry_fill',ts=T+3,qty=1,fee=1))
    def send(self,e,m=None):
        self.pin=transact(self.a,self.b,self.pin,e,m or {},10)
    def test_prefill(self):
        with self.assertRaisesRegex(ValueError,'marks'):self.send(request('b',T+4),{'a':(T+1,100)})
        self.send(request('b',T+4),{'a':(T+3,100)})
    def test_midnight(self):
        self.send(dict(message='x',token='a',action='exit_request',qty=1,ts=T+5))
        self.send(dict(message='y',token='a',action='exit_fill',cycle='x',ts=T+6,qty=1,gross=-110,fee=1))
        with self.assertRaisesRegex(ValueError,'daily risk'):self.send(request('b',T+7))
        self.send(request('b',T+900000))
    def test_rollback(self):
        self.pin,raw=self.first
        self.a.write_bytes(raw)
        with self.assertRaisesRegex(ValueError,'checkpoint mismatch'):self.send(request('b',T+5))
    def test_missing(self):
        import sqlite3
        self.b.unlink()
        with self.assertRaises(sqlite3.OperationalError):self.send(request('b',T+4),{'a':(T+3,100)})
        self.assertFalse(self.b.exists())
class Clock(unittest.TestCase):
    def test_timing(self):
        from timing import inspect
        e=dict(bar_end=1790000000000,available=1790000000001,received=1790000000003,decided=1790000000006,
               recorded=1790000000009,complete=True,synchronized=True,instrument='A',version='test',source='synthetic',digest='a')
        seen={}
        for kw,reason in [({'received':None},'missing_or_cutoff'),({'available':1790000000004},'clock'),
                         ({'recorded':1796083200000},'missing_or_cutoff'),({'complete':False},'unverified'),
                         ({'synchronized':False},'unverified')]:
            self.assertEqual(inspect(dict(e,**kw),seen),reason)
        self.assertEqual(inspect(e,seen),dict(delivery_ms=2,processing_ms=3,recording_ms=3,order_allowed=False))
        self.assertEqual(inspect(e,seen),'duplicate')
        self.assertEqual(inspect(dict(e,digest='b'),seen),'revision')
if __name__=='__main__':unittest.main()
