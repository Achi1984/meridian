import unittest
from execution import split, leg, detail, evaluate, MIN
from quotes import _quote
from opportunity import evaluate as prices


def book(req, size=1):
    b = dict(request=req, received=req+2, asof=req+1,
             bids=dict(levels=[[100-i,size] for i in range(20)]),
             asks=dict(levels=[[101+i,size] for i in range(20)]))
    return dict(schema=1, ms=0, start=req, obs={'WLD:book':b,'ALGO:book':b})


def example():
    p = dict(arm='WLD', start=0, entry=100, side=-1, exit_known=30)
    books = [book(11), book(32)]
    e = dict(arm='WLD', position_start=0, bar=0, position_side=-1, model_seen=10,
             status='confirmed', reserved=201, windows=prices(books,p,201,10,MIN))
    return e,p,books


class Test(unittest.TestCase):
    def test_flip(self):
        r=split(-2,3)
        self.assertEqual((r['extra_loss'],r['profit_missed'],r['delta']),(2,3,-5))

    def test_protection(self):
        r=split(2,-3)
        self.assertEqual((r['profit_saved'],r['loss_avoided'],r['delta']),(2,3,5))

    def test_null(self):
        self.assertIsNone(split(None,1))
        self.assertIsNone(split(0,None))

    def test_invalid(self):
        for v in (True,float('inf'),float('nan')):
            with self.assertRaises(ValueError):
                split(v,0)

    def test_identity(self):
        for x in range(-10,11):
            for y in range(-10,11):
                r=split(x,y)
                self.assertEqual(x-y,r['profit_saved']+r['loss_avoided']-r['profit_missed']-r['extra_loss'])

    def test_short(self):
        d=detail(*example())
        self.assertEqual(d['contracts'],2)
        self.assertEqual(d['early']['best_contracts'],1)
        self.assertEqual(d['early']['impact_usdt'],1)
        self.assertAlmostEqual(d['early']['fee'],203*.0008)
        self.assertEqual(d['effect']['delta'],0)
        self.assertIsNone(d['early']['actual_slippage'])

    def test_long_units(self):
        books=[book(11)]
        q=_quote(books,'ALGO-120',1,2,10,True)
        d=leg(books,'ALGO-120',1,2,10,q)
        self.assertEqual(d['impact_usdt'],10)
        self.assertEqual(d['impact_bp'],50)
        self.assertAlmostEqual(d['fee'],1990*.0007)

    def test_depth(self):
        books=[book(11),book(12,10)]
        q=_quote(books,'WLD',1,21,10,True)
        self.assertEqual(leg(books,'WLD',1,21,10,q)['missing'],1)

    def test_size(self):
        e,p,b=example()
        e['reserved']=100
        with self.assertRaises(ValueError):
            detail(e,p,b)

    def test_wrong_position(self):
        e,p,b=example()
        p['start']=1
        with self.assertRaises(ValueError):
            detail(e,p,b)

    def test_invalid_first(self):
        e,p,b=example()
        b[0]['obs']['WLD:book']['asof']=10
        with self.assertRaises(ValueError):
            detail(e,p,b)

    def test_shared(self):
        e,p,b=example()
        e['windows']['journal']['strict']['status']='shared_book'
        self.assertIsNone(detail(e,p,b)['effect'])

    def test_two_phases(self):
        j=dict(trades=[],opens={},pins={},boundaries={})
        for result in evaluate(j,[],[],1798761600000-MIN,1798761600000+MIN).values():
            self.assertIsNone(result['portfolio_delta'])
            self.assertIsNone(result['paired_only'])
