import unittest
from timing import OfflineCapture,chain,LIMIT
from audit import run
from minimum import screens
class Receipt(unittest.TestCase):
    def setUp(self):
        self.t=1797438600000
        self.k='WLD/'+str(self.t)
        self.r=OfflineCapture()
        self.stages='bar_final received signal decision arrival fill'.split()
    def feed(self,error=0):
        for i,s in enumerate(self.stages):self.r.append(self.k,s,self.t+i,error,i)
        return self.r.events[self.k]
    def test_exact(self):self.assertEqual(chain(self.k,self.t+5,self.feed()),'time_only')
    def test_retro(self):self.assertEqual(chain(self.k,self.t,self.feed()),'model_precedes_fill')
    def test_uncertain(self):self.assertEqual(chain(self.k,self.t+5,self.feed(2)),'uncertain')
    def test_no_events(self):self.assertEqual(chain(self.k,self.t,[]),'missing')
    def test_incomplete(self):self.assertRaises(ValueError,chain,self.k,self.t,self.feed()[:-1])
    def test_wrong_bot(self):self.assertRaises(ValueError,chain,'ALGO240/'+str(self.t),self.t,self.feed())
    def test_duplicate(self):
        self.feed()
        self.assertFalse(self.r.append(self.k,'signal',self.t+2,0,2))
        self.assertRaises(ValueError,self.r.append,self.k,'signal',self.t+3,0,2)
    def test_out_of_order(self):
        self.r.append(self.k,'bar_final',self.t,0,0)
        self.assertRaises(ValueError,self.r.append,self.k,'received',self.t-1,0,1)
    def test_gap(self):self.assertRaises(ValueError,self.r.append,self.k,'signal',self.t,0,2)
    def test_time_limit(self):self.assertRaises(ValueError,self.r.append,self.k,'bar_final',LIMIT-1,1,0)
    def test_uncalibrated(self):self.assertRaises(ValueError,self.r.append,self.k,'bar_final',self.t,None,0)
    def test_actual(self):
        d=run()
        self.assertEqual(len(d['algo']),4)
        self.assertEqual([x['n'] for x in d['wld'] if x.get('stop_before_log',0)>0],[6,16])
        self.assertEqual([x['n'] for x in d['wld'] if x['after_bar']],[5])
        self.assertTrue(all(x['lag']>0 for x in d['wld']))
        self.assertTrue(all(x['execution']=='missing' for x in d['algo']+d['wld']))
    def test_screens(self):
        a=list(screens())
        self.assertEqual(len(set(x[0] for x in a)),32)
        self.assertTrue(all(x[-1]=='GESPERRT' for x in a))
