import unittest,tempfile,sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from shared import initialize,transact,Request
T=1797979500000
def ticket(k,c,t=T,n=10):
    return dict(message='r'+k,token=k,action='reserve',ts=t,
                request=vars(Request(k,k,c,t,1,n,100,5,1)))
class Simulation(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path=tmp.name+'/synthetic.db'
        self.pin=initialize(self.path,(3000,1500,1800,200,{'ENA':'alt','ICP':'alt'}),['a','b'])
    def send(self,e,marks=None):
        self.pin=transact(self.path,self.pin,e,marks or {},10)
    def test_duplicates(self):
        self.send(ticket('a','ENA'))
        pin=self.pin
        self.send(ticket('a','ENA'))
        self.assertEqual(self.pin,pin)
        with self.assertRaisesRegex(ValueError,'shared signal'):self.send(ticket('b','ENA',n=1))
        with self.assertRaisesRegex(ValueError,'unknown account'):self.send(ticket('c','ICP',n=1))
        self.send(ticket('b','ICP',n=1))
    def test_concentration(self):
        self.send(ticket('a','ENA'))
        for e in [ticket('b','ICP',n=9),ticket('b','ENA',T+1,6)]:
            with self.assertRaisesRegex(ValueError,'concentration'):self.send(e)
        self.send(ticket('b','ICP',n=8))
    def test_race(self):
        original=self.pin
        def submit(k):
            try:return transact(self.path,original,ticket(k,'ENA'),{},10)
            except ValueError as ex:
                self.assertIn('stale pin',str(ex))
        with ThreadPoolExecutor(2) as ex:results=list(ex.map(submit,['a','b']))
        self.assertEqual(sum(bool(x) for x in results),1)
    def test_mark(self):
        self.send(ticket('a','ENA'))
        self.send(dict(message='i',token='a',action='entry_fill',qty=10,fee=10,ts=T))
        q=ticket('b','ICP',T+11,2)
        for marks in [{},{'a':(T,100)},{'a':(T+11,80)}]:
            with self.assertRaisesRegex(ValueError,'marks'):self.send(q,marks)
        self.send(q,{'a':(T+11,99)})
    def test_corrupt(self):
        with closing(sqlite3.connect(self.path)) as db,db:db.execute("UPDATE simulation SET body='{}'")
        with self.assertRaisesRegex(ValueError,'modified'):self.send(ticket('a','ENA'))
    def test_exit_allowed(self):
        self.send(ticket('a','ENA'))
        for e in [dict(message='i',action='entry_fill',qty=10,fee=300),dict(message='x',action='exit_request',qty=10),
                  dict(message='f',action='exit_fill',qty=10,fee=10,gross=-100,cycle='x')]:
            self.send(dict(e,token='a',ts=T))
        with self.assertRaisesRegex(ValueError,'daily risk'):self.send(ticket('b','ICP',n=1))
if __name__=='__main__':unittest.main()
