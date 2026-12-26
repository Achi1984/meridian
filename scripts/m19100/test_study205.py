import unittest
from study205 import simulate,signals,EARLY,STEP,BLOCK,END
from history import LOCK

class Study(unittest.TestCase):
    def setUp(self):
        self.events=[(EARLY-i*BLOCK,100,100,1,False,False) for i in range(200,0,-1)]
        self.stop=EARLY+4*BLOCK
        self.opens={EARLY+STEP:101.,EARLY+BLOCK+STEP:80.,self.stop-STEP:102.}

    def test_fill_delay_and_fee(self):
        self.events.append((EARLY,102,100,2,True,False))
        j,_=simulate(self.events,self.opens,EARLY,self.stop,14)
        self.assertEqual((j[0]['entry'],j[0]['exit'],j[0]['reason']),(EARLY+STEP,self.stop-STEP,'terminal'))
        self.assertAlmostEqual(j[0]['notional'],510.)
        self.assertAlmostEqual(j[0]['pnl'],510/101*(1-.0014*203))

    def test_brake_and_scale(self):
        events=self.events+[(EARLY,102,100,1,True,False),
            (EARLY+BLOCK,80,100,1,False,True),(EARLY+2*BLOCK,110,100,1,True,False)]
        j,dd=simulate(events,self.opens,EARLY,self.stop,7,capital=500)
        self.assertEqual(len(j),1)
        self.assertEqual(j[0]['reason'],'breaker')
        self.assertGreater(dd,20)
        self.assertAlmostEqual(j[0]['notional']*1.0007,500)

    def test_warm_and_lock(self):
        with self.assertRaises(ValueError):
            simulate([(EARLY,1,1,1,False,False)],{},EARLY,self.stop,7)
        with self.assertRaises(ValueError):
            simulate([],{},EARLY,LOCK,7)

    def test_prefix(self):
        bars={i*BLOCK:(10,11,9,10) for i in range(21)}
        a=list(signals(bars))
        bars[21*BLOCK]=(10,15,9,14)
        b=list(signals(bars))
        self.assertEqual(a,b[:-1])
        self.assertTrue(b[-1][-2])
