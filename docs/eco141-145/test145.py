from budget import Pool,Request
from dataclasses import replace
import unittest,tempfile
T=1798449300000
R=Request('a','1','ALGO',T,1,10,100,5,1)
L=(3000,1500,1800,100,{'ALGO':'crypto','WLD':'crypto'})
class Test(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.path=d.name+'/pool'
        self.connect()
        self.p.apply('0','a','reserve',request=R,ts=T)
    def connect(self):
        self.p=Pool(self.path,*L)
        self.addCleanup(self.p.close)
    def fill(self):
        self.p.apply('1','a','entry_fill',10,ts=T,fee=10)
    def test_loss(self):
        self.fill()
        a=self.p.apply
        a('2','a','funding',ts=T,funding=4)
        a('3','a','exit_request',10,ts=T)
        a('4','a','exit_fill',6,ts=T,fee=6,gross=-80,cycle='3')
        self.assertEqual(self.p.state()['remaining'],-24)
        with self.assertRaisesRegex(ValueError,'daily risk'):
            a('5','b','reserve',ts=T,request=replace(R,token='b',coin='WLD',lots=1))
        a('6','a','exit_fill',4,ts=T,fee=4,gross=100,cycle='3')
        self.p.close()
        self.connect()
        self.assertFalse(self.p.apply('6','a','exit_fill',4,ts=T,fee=4,gross=100,cycle='3'))
        self.assertEqual(self.p.state()['used'],104)
        self.assertEqual(self.p.state()['risk'],0)
    def test_day(self):
        self.fill()
        self.p.apply('2','a','funding',ts=1798498799999,funding=3)
        self.assertEqual(self.p.state()['used'],13)
        self.p.apply('3','a','funding',ts=1798498800000,funding=-9)
        self.assertEqual(self.p.state()['remaining'],40)
        for t in (T,1798758000000):
            with self.assertRaises(ValueError):self.p.apply('4','a','funding',ts=t,funding=5)
    def test_partial(self):
        a=self.p.apply
        a('1','a','entry_fill',3,ts=T,fee=3)
        a('2','a','cancel_request',ts=T)
        self.assertEqual(self.p.state()['remaining'],30)
        a('3','a','cancel_ack',3,ts=T)
        self.assertEqual(self.p.state()['remaining'],79)
    def test_caps(self):
        for kw in [dict(account='2',lots=1),dict(side=-1,lots=6,loss=1),dict(coin='WLD',lots=9,loss=1)]:
            with self.assertRaises(ValueError):self.p.apply('1','b','reserve',ts=T,request=replace(R,token='b',**kw))
        self.assertEqual(self.p.state()['coins'],{'ALGO':1000})
    def test_missing(self):
        with self.assertRaises(ValueError):self.p.apply('1','a','entry_fill',10,ts=T)
        self.assertEqual(self.p.state()['risk'],70)
    def test_quote_evidence(self):
        from quotes import inspect
        t=1794304800000
        event=dict(source='synthetic',rights_confirmed=True,complete=True,feed='sip',ticker='IEF',published=t,received=t+1,window_end=t+10)
        r=dict(ts=t+2,bid='90',ask='91',bid_size=2,ask_size=3)
        self.assertFalse(inspect(event,[r])['release'])
        for kw in [dict(received=None),dict(feed='iex'),dict(complete=False),dict(window_end=1796083200000)]:
            with self.assertRaises(ValueError):inspect(dict(event,**kw),[r])
        for rows in [[],[r,r],[dict(r,ts=t)],[dict(r,bid='92')],[dict(r,ask_size=0)]]:
            with self.assertRaises(ValueError):inspect(event,rows)
if __name__=='__main__':unittest.main()
