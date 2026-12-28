import unittest,tempfile
from pathlib import Path
from receipt import Journal,STAGES
from replay import quote,D
from verify import verify
class Audit(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.path=Path(self.temp.name)/'synthetic.sqlite'
        self.k='WLD/1797438600000'
        self.t=1797438600000
        self.j=Journal(self.path)
    def tearDown(self):
        self.j.close()
        self.temp.cleanup()
    def add(self,i,err=0,shift=0):
        return self.j.ingest(self.k,i,STAGES[i],self.t+i*10+shift,err,'test')
    def test_restart(self):
        for i in range(6):self.add(i)
        pin=self.j.state(self.k)
        self.j.close()
        self.j=Journal(self.path)
        self.assertFalse(self.add(2))
        self.assertEqual(self.j.state(self.k),pin)
        self.assertTrue(pin['complete'])
    def test_conflict(self):
        self.add(0)
        self.assertRaises(ValueError,self.add,0,1)
    def test_gap(self):
        self.assertRaises(ValueError,self.add,1)
        self.assertEqual(self.j.state(self.k)['n'],0)
    def test_unknown(self):self.assertRaises(ValueError,self.add,0,None)
    def test_clock(self):
        self.add(0)
        self.assertRaises(ValueError,self.add,1,0,-12)
    def test_overlap(self):
        self.add(0)
        self.add(1,11)
        self.assertTrue(self.j.state(self.k)['uncertain'])
    def test_cutoff(self):
        self.k='ALGO240/1798761600000'
        self.assertRaises(ValueError,self.add,0)
    def test_change(self):
        self.add(0)
        pin=self.j.state(self.k)['pin']
        self.j.db.execute('delete from rehearsal120')
        self.assertNotEqual(self.j.state(self.k)['pin'],pin)
    def test_market(self):
        book={'asks':{D(2):1,D(3):2},'bids':{D(1):4}}
        self.assertEqual(quote(book,1,2),5)
        self.assertEqual(quote(book,-1,3),3)
        self.assertRaises(ValueError,quote,book,1,4)
        book['bids'][3]=2
        self.assertRaises(ValueError,quote,book,1,1)
    def test_independent(self):self.assertEqual(verify()['rechecked'],14)
