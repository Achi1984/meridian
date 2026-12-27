import unittest
from fractions import Fraction
from oracle25 import DAY, verify

def example():
    def leg(t,p):
        books = [dict(seq=i+1, exchange=t+d, received=t+d+40,
                      bids=[[p+i,2],[p+i-1,2]], asks=[[p+i+2,1],[p+i+4,3]])
                 for i,d in enumerate((-100,0,50,180))]
        return dict(decision=t, arrival=t+100, books=books)
    return dict(symbol='TEST_WLD', side=1, qty=3, fee_bp=10, funding=-1,
                entry=leg(DAY+1000,100), exit=leg(DAY+2000,110))

class IndependentOracle(unittest.TestCase):
    def test_long(self):
        self.assertEqual(verify(example()), dict(entry_value=316,exit_value=335,
            net=Fraction(17349,1000),entry_known=1,exit_known=1))
    def test_short(self):
        result=verify(dict(example(),symbol='TEST_ALGO',side=-1,funding=2))
        self.assertEqual(result['net'],Fraction(305-346+2)-Fraction(651,1000))
    def test_partial(self):
        r=verify(dict(example(), qty=5))
        self.assertEqual((r['entry_value'],r['exit_value'],r['net']), (422,446,None))
    def test_time_and_book_failures(self):
        for change in (dict(seq=9),dict(exchange=DAY+1100,received=DAY+1110),
                       dict(bids=[[105,1]]),dict(asks=[[104,True]])):
            with self.subTest(change=change):
                x=example()
                x['entry']['books'][2].update(change)
                with self.assertRaises(ValueError): verify(x)
    def test_missing_followup(self):
        x=example()
        x['exit']['books'].pop()
        with self.assertRaises(ValueError): verify(x)
    def test_invalid_arguments(self):
        for patch in (dict(qty=True),dict(side=False),dict(entry=None),dict(symbol='WLD')):
            with self.assertRaises(ValueError): verify(dict(example(),**patch))
