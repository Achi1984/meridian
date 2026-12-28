import unittest,tempfile
from dataclasses import replace
from concurrent.futures import ThreadPoolExecutor
from budget import Budget,Caps,Ticket
from audit import report,read,D
from research import sources

class Risk(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.path=self.temp.name+'/test.db'
        self.c=Caps(3000,1200,1700,170,{'ALGO':'crypto','ETH':'crypto','GLD':'other'})
        self.b=Budget(self.path,self.c)
        self.t=Ticket('A','test','ALGO',1000,1,1000,50,5)
    def tearDown(self):
        self.b.close()
        self.temp.cleanup()
    def second(self,**change):
        self.b.reserve(self.t)
        return self.b.reserve(replace(self.t,token='B',account='test2',**change))
    def test_duplicates(self):
        self.b.reserve(self.t)
        self.assertEqual(self.b.reserve(self.t),'duplicate')
        self.assertRaisesRegex(ValueError,'conflict',self.b.reserve,replace(self.t,loss=3))
    def test_parallel_signal(self):self.assertRaisesRegex(ValueError,'shared signal',self.second)
    def test_counter(self):self.assertRaisesRegex(ValueError,'instrument',self.second,direction=-1)
    def test_group(self):self.assertRaisesRegex(ValueError,'group',self.second,coin='ETH')
    def test_loss(self):self.assertRaisesRegex(ValueError,'loss',self.second,coin='GLD',loss=140)
    def test_gross(self):self.assertRaisesRegex(ValueError,'gross',self.second,coin='GLD',nominal=1999)
    def test_unknown(self):
        for t in (replace(self.t,loss=None),replace(self.t,coin='X'),replace(self.t,fees=0),replace(self.t,event=1798761600000)):
            self.assertRaises(ValueError,self.b.reserve,t)
    def test_hold(self):
        self.b.reserve(self.t)
        self.assertRaises(ValueError,self.b.advance,'A','closed')
        self.b.advance('A','open')
        self.b.close()
        self.b=Budget(self.path,self.c)
        self.assertRaises(ValueError,self.b.reserve,replace(self.t,token='B',event=1001))
        self.b.advance('A','closed')
        self.assertEqual(self.b.reserve(replace(self.t,token='B',event=1001)),'reserved')
    def test_atomic(self):
        def attempt(i):
            b=Budget(self.path,self.c)
            try:return b.reserve(replace(self.t,token=str(i),event=1000+i))
            except ValueError:return 'blocked'
            finally:b.close()
        with ThreadPoolExecutor(5) as pool:
            self.assertEqual(list(pool.map(attempt,range(5))).count('reserved'),1)
    def test_observed_overlap_fixture(self):
        # Synthetic amounts, no risk inference from actual trade records.
        w=read('independent135/results.json')['open_details']
        self.assertEqual(len(w),5)
        for i,r in enumerate(w):
            t=replace(self.t,token=str(i),account=r['branch'],coin=r['coin'],event=r['start'])
            if not i:self.assertEqual(self.b.reserve(t),'reserved')
            else:self.assertRaisesRegex(ValueError,'shared signal',self.b.reserve,t)
    def test_totals(self):
        table,s=report()
        self.assertEqual((len(table),s['closed'],s['opened']),(25,74,10))
        self.assertEqual(round(s['v12_open']),5000)
    def test_research(self):
        a=sources()
        self.assertEqual((a['matches'],len(a['same_date'])),(1,4))
        self.assertFalse(a['eligible'])
