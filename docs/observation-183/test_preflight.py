import unittest
from preflight import START,HOUR,funding_ok,evidenced
from power_check import rows,plan

class Evidence(unittest.TestCase):
    times=tuple(START+h*HOUR for h in (0,8,16))
    rates=tuple((t,0.0) for t in times)
    t=START+5*HOUR
    clock=dict(event=t,published=t+1,received=t+2,stored=t+3,as_of=t+4,final=True,primary=True)

    def test_schedule(self):
        self.assertTrue(funding_ok(self.times,self.rates))
        extra=(START+4*HOUR,0.0001)
        self.assertFalse(funding_ok(self.times,self.rates[:1]+(extra,)+self.rates[1:]))
        self.assertFalse(funding_ok(self.times+(extra[0],),self.rates))
    def test_rates(self):
        for bad in (None,True,float('nan'),float('inf')):
            self.assertFalse(funding_ok(self.times,((START,bad),)+self.rates[1:]))
        self.assertFalse(funding_ok(self.times,self.rates[:-1]))
        self.assertFalse(funding_ok(self.times,self.rates[:1]*3))
    def test_cash(self):
        self.assertFalse(evidenced('cash',self.clock))
        self.assertFalse(evidenced('cash',self.clock|dict(published=self.t-1),credit=self.t))
        self.assertTrue(evidenced('cash',self.clock,credit=self.t))
    def test_fx(self):
        for n in (False,0,None,-1):
            self.assertFalse(evidenced('fx_hour',self.clock,trades=n))
        self.assertTrue(evidenced('fx_hour',self.clock,trades=1))
    def test_venue(self):
        for kind in ('opening_auction','closing_auction'):
            self.assertFalse(evidenced(kind,self.clock))
            self.assertFalse(evidenced(kind,self.clock,venue='DUMMY_A',listing='DUMMY_B'))
            self.assertTrue(evidenced(kind,self.clock,venue='DUMMY_A',listing='DUMMY_A'))
    def test_capacity(self):
        table=list(rows())
        self.assertEqual(plan(178,table)[:2],(202,126))
        self.assertEqual(plan(1000,table)[:2],(246,154))
        self.assertEqual(plan(36582,table)[:2],(332,209))
        self.assertIsNone(plan(36583,table))
