import unittest,random
from dataclasses import replace
from depth import Clock,Book,DAY,example,evaluate,paired,F
from gates import assess,verdict,Evidence

class Checks(unittest.TestCase):
    clock=Clock(*(DAY+i for i in [0,5,10,20,30,40]))
    book=Book('TEST_WLD',1,DAY+8,DAY+11,((99,1),(98,2)),((101,2),(103,1)))
    def run_case(self,side='buy',qty=3,c=None,b=None):
        return evaluate('TEST_WLD',side,qty,8,c or self.clock,b or self.book,1)
    def test_bad_clocks(self):
        for k,v in [('event',DAY-1),('published',DAY+12),('received',None),('stored',True),
                    ('decision',DAY+41),('arrival',DAY+86400000)]:
            with self.assertRaises(ValueError):self.run_case(c=replace(self.clock,**{k:v}))
    def test_book_proof(self):
        for k,v in [('symbol','TEST_ALGO'),('seq',2),('exchange',DAY+12),('received',DAY+31),
                    ('bids',()),('asks',((99,8),)),('asks',((101,1),(101,1))),
                    ('bids',((99,1),(98,0)))]:
            with self.assertRaises(ValueError):self.run_case(b=replace(self.book,**{k:v}))
    def test_freshness(self):
        self.run_case(c=replace(self.clock,arrival=DAY+508))
        with self.assertRaises(ValueError):self.run_case(c=replace(self.clock,arrival=DAY+509))
    def test_sides(self):
        self.assertEqual(self.run_case()['full_vwap'],F(305,3))
        self.assertEqual(self.run_case('sell')['full_vwap'],F(295,3))
    def test_partial(self):
        a,b=example(quantity=6),example(DAY+1000,'sell',6,11)
        self.assertEqual(a['missing'],1)
        self.assertIsNone(a['full_vwap'])
        self.assertIsNone(paired(a,b,0,1)['delta'])
    def test_missing_cost(self):
        a,b=example(),example(DAY+1000,'sell',4,11)
        self.assertIsNone(paired(a,b,None,0)['net'])
        self.assertIsNone(paired(a,b,0,None)['delta'])
    def test_no_double_cost(self):
        a,b=example(),example(DAY+1000,'sell',4,11,7)
        r=paired(a,b,-1,10)
        self.assertEqual(r['net'],b['value']-a['value']-1-a['fee']-b['fee'])
        self.assertEqual(r['delta'],r['net']-10)
    def test_short(self):
        a,b=example(side='sell'),example(DAY+1000,'buy',4,11,-7)
        self.assertEqual(paired(a,b,1,0)['net'],a['value']-b['value']+1-a['fee']-b['fee'])
    def test_duplicate_time(self):
        with self.assertRaises(ValueError):paired(example(),example(DAY,'sell',4,11),0,0)
    def test_generated(self):
        rng=random.Random(606)
        for i in range(1000):
            side=rng.choice(['buy','sell'])
            qty=rng.randint(1,20)
            b=replace(self.book,bids=tuple((99-j,rng.randint(1,5)) for j in range(5)),
                      asks=tuple((101+j,rng.randint(1,5)) for j in range(5)))
            f=self.run_case(side,qty,b=b)
            self.assertEqual(f['filled']+f['missing'],qty)
            self.assertGreaterEqual(f['impact'],0)
    def test_gate(self):
        ev=Evidence(*([True]*8))
        self.assertEqual(verdict(ev)['technical'],'REVIEW_ONLY')
        for key in vars(ev):
            v=verdict(replace(ev,**{key:None}))
            self.assertFalse(v['activation'])
            self.assertEqual(v['gaps'],[key])
        with self.assertRaises(ValueError):assess([])
