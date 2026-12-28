import unittest,tempfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from reservations import Request,Pool
r=Request('a','paper1','ALGO',1798449300000,1,10,100,5,1)
limits=(2020,1600,1800,110,{'ALGO':'crypto','WLD':'crypto'})
class Tests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.path=d.name+'/test.db'
        self.connect()
    def connect(self):
        self.p=Pool(self.path,*limits)
        self.addCleanup(self.p.close)
    def add(self,x=r):
        return self.p.apply('new'+x.token,x.token,'reserve',request=x)
    def budget(self,n):
        s=self.p.state()
        self.assertEqual((s['gross_with_fee'],s['risk']),(101*n,6*n))
    def test_partial(self):
        self.add()
        a=self.p.apply
        a('1','a','entry_fill',4)
        a('2','a','cancel_request')
        a('3','a','entry_fill',2)
        with self.assertRaises(ValueError):a('4','a','cancel_ack',4)
        self.budget(10)
        a('5','a','cancel_ack',6)
        a('6','a','exit_request',6)
        self.budget(6)
        a('7','a','exit_fill',2,cycle='6')
        self.p.close()
        self.connect()
        a=self.p.apply
        self.assertFalse(a('7','a','exit_fill',2,cycle='6'))
        self.budget(4)
        a('8','a','exit_cancel_ack',2,cycle='6')
        a('9','a','exit_request',4)
        with self.assertRaises(ValueError):a('10','a','exit_fill',4,cycle='6')
        self.budget(4)
        a('11','a','exit_fill',4,cycle='9')
        self.budget(0)
    def test_duplicate(self):
        self.add()
        self.assertFalse(self.add())
        for x in (replace(r,lots=1),replace(r,token='b',account='paper2',lots=1)):
            with self.assertRaises(ValueError):self.add(x)
        self.budget(10)
    def test_limits(self):
        self.add()
        for kw in [dict(side=-1,lots=7),dict(coin='WLD',lots=9,loss=1),
                   dict(coin='WLD',lots=1,loss=50),dict(coin='WLD',lots=1,fee=1000)]:
            with self.assertRaises(ValueError):self.add(replace(r,token='b',**kw))
        self.add(replace(r,token='b',side=-1,lots=6))
        self.budget(16)
    def test_policy(self):
        with self.assertRaises(ValueError):Pool(self.path,3000,*limits[1:])
        for kw in [dict(event=1798758000000),dict(lots=True),dict(coin='?'),dict(fee=0)]:
            with self.assertRaises(ValueError):self.add(replace(r,**kw))
        self.budget(0)
    def test_parallel(self):
        def attempt(i):
            p=Pool(self.path,*limits)
            try:return p.apply(str(i),str(i),'reserve',request=replace(r,token=str(i),event=r.event+i))
            except ValueError:return False
            finally:p.close()
        with ThreadPoolExecutor(2) as pool:self.assertEqual(sum(pool.map(attempt,[0,1])),1)
        self.budget(10)
    def test_gross(self):
        self.p=Pool(':memory:',2020,1600,1800,10000,limits[-1])
        self.addCleanup(self.p.close)
        self.add()
        with self.assertRaisesRegex(ValueError,'pool'):
            self.add(replace(r,token='b',coin='WLD',unit=800,fee=211,lots=1,loss=1))
        self.budget(10)
    def test_receipt(self):
        from receipt import verify,D
        p=dict(at=r.event,entry=D('100'),qty=1,entry_fee=D('.07'))
        a=dict(position=p,observed_until=r.event+900000,closed=4,net=10,mode='paper',live=False,
               market='ALGO-USDT-SWAP',minutes=240,version='V12.67')
        self.assertEqual(verify(a,a,[])['state'],'pending')
        x=dict(**p,action='exit',exit_time=r.event+14400000,price=110,gross=10,exit_fee=D('.077'),
               funding=D('.1'),net=D('9.753'))
        b=dict(a,position=None,closed=5,net=10+x['net'],observed_until=x['exit_time']+900000)
        self.assertEqual(verify(a,b,[x])['net'],x['net'])
        for rows in [[],[x,x],[dict(x,exit_time=x['exit_time']-1)],[dict(x,funding=0)],[dict(x,exit_fee=0)]]:
            with self.assertRaises(ValueError):verify(a,b,rows)
if __name__=='__main__':unittest.main()
