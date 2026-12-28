import unittest,tempfile,hashlib
from concurrent.futures import ThreadPoolExecutor
from bridge import reserve,Relay,Path
from safe import create_pair,transact
from relay import Stamp
T=1790000000000//900000*900000
class Risk(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.pair=[Path(d.name)/k for k in ('a','b')]
        self.initial=create_pair(*self.pair,(1000,150,180,100,{'ALGO':'basket','ICP':'basket'}),['120','240'])
        self.r=Relay()
        self.record(120,100)
        self.record(240,400)
    def record(self,h,delay,t=T):
        for i,k in enumerate(self.r.trace.stages):
            s=Stamp(k,t+delay+i*10,1,('archive','reader','producer','receiver')[i],'a'*64)
            self.r.append(h,t,s.version,f'{h}/{t}/{i}',s)
    def send(self,h,pin,dt=500,t=T):
        b=self.r.export()
        return reserve(self.pair,pin,b,hashlib.sha256(b).hexdigest(),h,t,t+dt,500,{})
    def test_async_duplicate(self):
        pin=self.send(120,self.initial,200)
        with self.assertRaisesRegex(ValueError,'shared signal'):self.send(240,pin)
        self.assertEqual(self.send(120,pin,200),pin)
    def test_reverse(self):
        pin=self.send(240,self.initial)
        with self.assertRaisesRegex(ValueError,'shared signal'):self.send(120,pin,501)
    def test_incomplete(self):
        self.r=Relay()
        with self.assertRaises(ValueError):self.send(120,self.initial)
    def test_timing(self):
        for dt in (130,630):
            with self.assertRaises(ValueError):self.send(120,self.initial,dt)
    def test_concurrent(self):
        def attempt(h):
            try:return self.send(h,self.initial)
            except ValueError as e:
                self.assertIn('stale pin',str(e))
                return None
        with ThreadPoolExecutor(2) as pool:
            result=list(pool.map(attempt,[120,240]))
        self.assertEqual(sum(bool(x) for x in result),1)
    def test_other_bar(self):
        pin=self.send(120,self.initial)
        self.record(240,400,T+900000)
        with self.assertRaisesRegex(ValueError,'concentration'):self.send(240,pin,t=T+900000)
    def test_cluster(self):
        pin=self.send(120,self.initial)
        r=dict(token='b',account='240',coin='ICP',event=T,side=-1,lots=1,unit=90,loss=5,fee=1)
        with self.assertRaisesRegex(ValueError,'concentration'):
            transact(*self.pair,pin,dict(token='b',message='b',action='reserve',ts=T+501,request=r),{},500)
    def test_bad_snapshot(self):
        with self.assertRaises(ValueError):reserve(self.pair,self.initial,self.r.export(),'0'*64,120,T,T+500,500,{})
if __name__=='__main__':unittest.main()
