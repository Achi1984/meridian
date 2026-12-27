import unittest,random
from replay import DAY,simulate,fixture,assess
from costs24 import allocate,CATEGORIES

def example():
    return fixture('TEST_ALGO',1,DAY+1000,DAY+5000)
class Replay(unittest.TestCase):
    def test_arrival(self):
        r=simulate(example())
        self.assertEqual((r['entry']['known'],r['entry']['arrival_seq']),(1,2))
        self.assertEqual(r['entry']['fills'],[(10002,2),(10004,1)])
        self.assertIsNone(r['executable_net'])
    def test_no_early(self):
        x=example()
        x['entry']['available']+=11
        with self.assertRaises(ValueError): simulate(x)
    def test_partial(self):
        x=example()
        x['exit']['books'][1]['bids']=[[10004,1]]
        self.assertIsNone(simulate(x)['synthetic_net'])
    def test_floor(self):
        with self.assertRaises(ValueError): assess('TEST_ALGO',1,989999,990000,14400000)
    def test_ambiguous(self):
        self.assertEqual(assess('TEST_WLD',-1,300,400,1800000,True),'ORDER_UNRESOLVED')
    def test_day_two(self):
        self.assertEqual(assess('TEST_WLD',1,500,700,88200000),'SYNTHETIC_ONLY')
    def test_random(self):
        gen=random.Random(240)
        for i in range(1000):
            x=fixture('TEST_WLD' if i%2 else 'TEST_ALGO',gen.choice([-1,1]),DAY+500,DAY+2000,
                      gen.randint(1,9),gen.randint(-30,30))
            x['funding']=gen.randint(-4,4)
            self.assertEqual(simulate(x)['synthetic_net'] is None,x['qty']>6)
class Cost(unittest.TestCase):
    weights=dict(ALGO240=2500,WLD=2500,other=5000)
    def test_missing(self):
        self.assertIsNone(allocate([])['confirmed_cents'])
    def test_once(self):
        line=('1','ai',500,self.weights)
        with self.assertRaises(ValueError): allocate([line,line])
    def test_allocated(self):
        r=allocate([(k,k,101,self.weights) for k in CATEGORIES])
        self.assertEqual(sum(r['confirmed_cents'].values()),606)
